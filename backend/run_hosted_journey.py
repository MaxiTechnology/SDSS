"""Opt-in HTTPS acceptance. Requires a NEW loopback rc_hosted database and test certificate.
Uses synthetic credentials and does not send anything to Cloudflare.
"""
from contextlib import contextmanager
import os
import re
from pathlib import Path
import secrets
import socket
import ssl
import subprocess
import sys
import time
from uuid import uuid4

import httpx
from psycopg.conninfo import conninfo_to_dict

import academic_setup
import auth
import billing
import database
import hosted

ORIGIN = 'https://127.0.0.1:8553'


@contextmanager
def serve(cert, key, verify):
    process = subprocess.Popen([sys.executable,'-m','uvicorn','production:app','--host','127.0.0.1',
                                '--port','8553','--no-access-log','--ssl-keyfile',str(key),
                                '--ssl-certfile',str(cert)])
    try:
        for _ in range(120):
            if process.poll() is not None:
                raise RuntimeError('Test server stopped.')
            try:
                if httpx.get(ORIGIN+'/api/health',verify=verify,trust_env=False).status_code==200:
                    break
            except httpx.TransportError:
                time.sleep(.2)
        else:
            raise RuntimeError('No HTTPS test server.')
        yield
    finally:
        process.terminate()
        try:
            process.wait(timeout=15)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
            raise


def run():
    config=conninfo_to_dict(os.environ['SDSS_ACADEMIC_TEST_DATABASE_URL'])
    if (os.getenv('SDSS_RUN_BROWSER_DATABASE_TESTS')!='1' or config.get('host')!='127.0.0.1'
            or not re.fullmatch(r'rc_hosted(?:_[0-9a-f]{10})?',config.get('dbname','')) or config.get('sslmode')!='verify-full'
            or any(config.get(k) for k in ('options','service','hostaddr'))):
        raise SystemExit('Use a new TLS loopback rc_hosted database only.')
    with socket.socket() as test:
        test.bind(('127.0.0.1',8553))
    cert=Path(os.environ['SDSS_TEST_CERT'])
    key=Path(os.environ['SDSS_TEST_KEY'])
    verify=ssl.create_default_context(cafile=str(cert))
    os.environ.update(DATABASE_URL=os.environ['SDSS_ACADEMIC_TEST_DATABASE_URL'],
                      SDSS_ALLOWED_ORIGINS=ORIGIN, SDSS_HOSTED_DEMO=hosted.MODE,
                      CLOUDFLARE_ACCOUNT_ID=secrets.token_hex(16),
                      CLOUDFLARE_API_TOKEN=secrets.token_urlsafe(32))
    with database.connect() as c:
        assert c.execute("SELECT current_database() LIKE 'rc_hosted%' AND inet_server_addr()='127.0.0.1' AS ok").fetchone()['ok']
    hosted.initialize()
    passwords={name:secrets.token_urlsafe(32) for name in ('operator','owner','other')}
    auth.bootstrap_administrator('operator','Test Operator',passwords['operator'])
    try:
        hosted.initialize()
    except RuntimeError:
        pass
    else:
        raise AssertionError("Reinitialization should be refused")
    for name in ('owner','other'):
        academic_setup.add_owner(billing.Registration(username=name,display_name=name,password=passwords[name]))
    with database.connect() as c:
        database.migrate(c)
        hosted.verify(c)
    print("Verified hosted initialization, TLS, migrations 1-19, replay, role and RLS guard.",flush=True)

    def browser():
        return httpx.Client(base_url=ORIGIN,headers={'Origin':ORIGIN,'Connection':'close'},verify=verify,trust_env=False,timeout=25)

    def sign(name):
        client=browser()
        response=client.post('/api/auth/login',json=dict(username=name,password=passwords[name]))
        assert response.status_code==200
        assert all(x in response.headers['set-cookie'].lower() for x in ('__host-','secure','httponly','samesite=strict'))
        data=response.json()
        client.headers['X-CSRF-Token']=data['csrf_token']
        if data['user']['must_change']:
            assert client.get('/api/billing').status_code==403
            new=secrets.token_urlsafe(32)
            updated=client.post('/api/auth/change-password',json=dict(current_password=passwords[name],new_password=new))
            assert updated.status_code==200
            passwords[name]=new
            client.headers['X-CSRF-Token']=updated.json()['csrf_token']
        return client

    base='/api/billing'
    team=base+'/members'
    with serve(cert,key,verify):
        anon=browser()
        index=anon.get('/')
        assert index.status_code==200 and 'max-age' in index.headers['strict-transport-security']
        assert anon.get(re.search(r'src="(/assets/[^"]+\.js)"',index.text)[1]).status_code==200
        assert not anon.get('/api/auth/session').json()['registration']
        assert anon.post('/api/auth/register',json=dict(username='blocked',display_name='Blocked',password=secrets.token_urlsafe(32))).status_code==403
        assert anon.get(base,headers={'X-SDSS-Hosted-Demo':hosted.MODE}).status_code==401
        assert anon.post('/api/auth/login',headers={'Origin':'https://foreign.invalid'},json=dict(username='owner',password=passwords['owner'])).status_code==403
        owner,other,admin=map(sign,('owner','other','operator'))
        feedback = owner.post('/api/feedback',json=dict(request_id=str(uuid4()),category='Question',
            subject='Synthetic hosted question',message='Can I compare these offers?',rating=5))
        assert feedback.status_code==201
        review_path='/api/admin/feedback/'+feedback.json()['id']
        assert other.get(review_path).status_code==owner.get(review_path).status_code==403
        submission=admin.get(review_path).json()
        assert submission['rating']==5
        assert admin.patch(review_path,json=dict(status='Closed',expected_updated_at=submission['updated_at'])).status_code==200
        assert owner.get(base+'/revenue').status_code==owner.get('/api/auth/users').status_code==403
        assert admin.get('/api/auth/users').status_code==200
        assert other.get(team).status_code==402
        assert owner.post(base+'/checkout',headers={'X-CSRF-Token':'wrong'},json={}).status_code==403
        data=owner.get(base).json()
        assert data['demo'] and data['ai_mode']=='cloudflare' and data['subscription']['plan']=='free'
        assert len(data['plans'])==4
        project='/api/projects/'+str(uuid4())
        assert owner.post('/api/projects',json=dict(id=project.split('/')[-1],name='Synthetic supplies',currency='USD')).status_code==201
        assert other.get(project).status_code==404
        assert owner.get(project+'/weights/ai').status_code==402

        def checkout(plan,action):
            transaction=owner.post(base+'/checkout',json=dict(plan=plan,request_id=str(uuid4()))).json()
            path=base+'/checkout/'+transaction['id']+'/'+action
            assert other.post(path).status_code==404
            assert owner.post(path).status_code==200
            assert owner.post(path).status_code==200
            return owner.get(base).json()['subscription']['plan']

        assert checkout('business','decline')=='free'
        assert checkout('professional','confirm')=='professional'
        assert owner.get(team).status_code==402
        assert checkout('business','confirm')=='business'
        assert owner.get(team).json()['limit']==10
        entries={}
        for i in range(3):
            supplier=str(uuid4())
            assert owner.post(project+'/suppliers',json=dict(id=supplier,name='Sample '+str(i))).status_code==201
            entries[supplier]=dict(price=str(10+i),quality=str(95-i))
        criteria=[dict(id='price',name='Price',unit='USD',direction='cost'),
                  dict(id='quality',name='Quality',unit='points',direction='benefit')]
        assert owner.put(project+'/criteria',json=dict(criteria=criteria,expected_revision=0)).status_code==200
        assert owner.put(project+'/weights/manual',json=dict(weights={'price':'50','quality':'50'},
                        approved=True,criteria_revision=1,expected_revision=0)).status_code==200
        context=owner.get(project+'/matrix').json()['context']
        assert owner.put(project+'/matrix',json=dict(entries=entries,context=context,expected_revision=0)).status_code==200
        ranking=owner.post(project+'/rankings',json=dict(context=context,matrix_revision=1)).json()
        decision=str(uuid4())
        assert owner.post(project+'/decisions',json=dict(id=decision,ranking_id=ranking['id'],expected_version=0,
                          action='approve',supplier_id=ranking['snapshot']['result']['rows'][0]['id'],confirmed=True)).status_code==200
        report=project+'/decisions/'+decision+'/report.pdf'
        assert owner.get(report).content.startswith(b'%PDF')
        assert other.get(report).status_code==404
        assert owner.get(project+'/weights/ai').status_code==200
        invite=dict(username='reviewer',display_name='Synthetic Reviewer',role='approver',password=secrets.token_urlsafe(32))
        assert owner.post(team,json={**invite,'role':'administrator'}).status_code==422
        assert owner.post(team,json=invite).status_code==201
        passwords['reviewer']=invite['password']
        member=sign('reviewer')
        assert member.get(team).status_code==403
        for n in range(8):
            assert owner.post(team,json={**invite,'username':'seat-'+str(n),'password':secrets.token_urlsafe(32)}).status_code==201
        assert owner.post(team,json={**invite,'username':'excess'}).status_code==402
        reviewer=next(m for m in owner.get(team).json()['members'] if m['username']=='reviewer')
        assert owner.delete(team+'/'+reviewer['id']).status_code==204
        assert member.get(base).status_code==401
        invoice=base+'/invoices/'+str(owner.get(base).json()['transactions'][0]['number'])
        assert 'SIMULATION ONLY' in owner.get(invoice).text and other.get(invoice).status_code==404
        metrics=admin.get(base+'/revenue').json()
        assert (metrics['mrr'],metrics['arr'],metrics['real_revenue'])==(4900,58800,0)
        # Fill the real usage window locally, without an external provider.
        workspace=data['subscription']['workspace_id']
        with database.connect() as c:
            c.execute('INSERT INTO public.academic_usage(bucket,used) VALUES (%s,5)',('ai:minute:'+workspace,))
        payload=dict(id=str(uuid4()),expected_revision=0,criteria_revision=1,consent=True,expected_mode='cloudflare',priorities='Cost first')
        assert owner.post(project+'/weights/ai/suggest',json=payload).status_code==429
        print("Verified hosted SPA, login, owner rotation, CSRF, origin, roles, seats, isolation, simulation, invoices, metrics and AI quota.",flush=True)
    with serve(cert,key,verify):
        assert admin.get(review_path).json()['status']=='Closed'
        print("Verified local academic feedback persistence and administrator restrictions after restart.")
        assert owner.get(project).status_code==200
        assert owner.get(base).json()['subscription']['plan']=='business'
        assert owner.get(invoice).status_code==200
        assert owner.get(report).content.startswith(b'%PDF')
        assert owner.post(project+'/weights/ai/suggest',json=payload).status_code==429
        print("Verified hosted HTTPS process restart, session, project, invoice, plan and persistent quota.")


if __name__=='__main__':
    run()
