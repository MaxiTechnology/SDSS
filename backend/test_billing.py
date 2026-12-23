"""Only the explicit Stage 1 disposable database may run multi-tenant integration tests."""
import os
import secrets
from uuid import uuid4
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient
import pytest
from psycopg import sql

import auth
import billing
import database
import demo
from app import app

pytestmark = pytest.mark.auth_required
ORIGIN = 'http://127.0.0.1:5173'


def browser():
    return TestClient(app,base_url=ORIGIN,headers={'Origin':ORIGIN})


def test_no_public_simulator_by_default():
    client = browser()
    assert client.get('/api/billing').status_code==401
    assert client.post('/api/auth/register',json=dict(username='blocked',display_name='Blocked',
                       password=secrets.token_urlsafe(24))).status_code==403
    assert not billing.demo_enabled()


@pytest.fixture
def demo_schema(monkeypatch):
    url = os.getenv('SDSS_PROFILE_TEST_DATABASE_URL')
    if not url:
        pytest.skip('Requires the disposable loopback test database.')
    monkeypatch.setenv('DATABASE_URL',url)
    monkeypatch.setenv('SDSS_ALLOWED_ORIGINS',ORIGIN)
    monkeypatch.setattr(billing,'demo_schema',None)
    schema = 'sdss_demo_'+uuid4().hex
    demo.configure(schema,True)
    secret = secrets.token_urlsafe(24)
    try:
        database.open_pool(min_size=1,max_size=5)
        with database.connect() as c:
            database.migrate(c)
        yield secret
    finally:
        database.close_pool()
        with database.connect() as c:
            assert c.execute("SELECT current_schema() AS name").fetchone()['name']==schema
            c.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))


@pytest.fixture
def isolated(demo_schema):
    auth.bootstrap_administrator('admin','Local administrator',demo_schema)
    return demo_schema


def sign(name, secret, register=True):
    client = browser()
    data = dict(username=name,password=secret)
    if register:
        data['display_name']=name.title()
    response = client.post('/api/auth/register' if register else '/api/auth/login',json=data)
    assert response.status_code==(201 if register else 200),response.status_code
    client.headers['X-CSRF-Token']=response.json()['csrf_token']
    return client


def start(client, plan='professional', kind='change'):
    payload = dict(request_id=str(uuid4()),plan=plan,kind=kind)
    path = '/api/billing/checkout'
    assert client.post(path,json={**payload,'amount':1}).status_code==422
    response = client.post(path,json=payload)
    assert response.status_code==200,response.text
    assert client.post(path,json=payload).json()==response.json()
    return path+'/'+response.json()['id']


def overview(client):
    response = client.get('/api/billing')
    assert response.status_code==200,response.text
    return response.json()


def recover(monkeypatch,username,secret):
    database.close_pool()
    monkeypatch.setenv('DATABASE_URL',os.environ['SDSS_PROFILE_TEST_DATABASE_URL'])
    prompts = iter([secret,secret])
    monkeypatch.setattr(demo,'getpass',lambda _:next(prompts))
    demo.recover_user(billing.demo_schema,username)


def presentation_records():
    with database.connect() as c:
        rows = {}
        for table in ('workspaces','subscriptions','payment_transactions','payment_events',
                      'invoices','subscription_history','subscription_plans'):
            rows[table] = c.execute(sql.SQL('SELECT * FROM {} ORDER BY 1').format(sql.Identifier(table))).fetchall()
        rows['users'] = c.execute('SELECT id,username,role,workspace_id,active,must_change FROM auth_users ORDER BY id').fetchall()
        for workspace in rows['workspaces']:
            c.execute("SELECT set_config('sdss.workspace',%s,true)",(str(workspace['id']),))
            rows[workspace['id']] = c.execute('SELECT * FROM purchasing_projects ORDER BY id').fetchall()
        return rows


def test_recovery_for_each_seeded_user(demo_schema,monkeypatch):
    demo.seed(demo_schema)
    passwords = dict.fromkeys(demo.DEMO_USERS,demo_schema)
    clients = {name:sign(name,demo_schema,False) for name in passwords}
    records = presentation_records()
    shared = auth.token_hash('ip:synthetic-test')
    for name in demo.DEMO_USERS:
        with database.connect() as c:
            user_id = c.execute('SELECT id FROM auth_users WHERE username=%s',(name,)).fetchone()['id']
            keys = [auth.token_hash('account:'+name),auth.token_hash('password-change:'+str(user_id))]
            for key in [*keys,shared]:
                c.execute("""INSERT INTO auth_login_limits(key,failures,window_started,blocked_until)
                             VALUES (%s,5,now(),now()+interval '5 minutes') ON CONFLICT DO NOTHING""",(key,))
        old = passwords[name]
        assert browser().post('/api/auth/login',json=dict(username=name,password=old)).status_code==429
        passwords[name] = secrets.token_urlsafe(27)
        recover(monkeypatch,name,passwords[name])
        assert presentation_records()==records
        with database.connect() as c:
            assert not c.execute('SELECT 1 FROM auth_login_limits WHERE key=ANY(%s)',(keys,)).fetchone()
            assert c.execute('SELECT 1 FROM auth_login_limits WHERE key=%s',(shared,)).fetchone()
        assert clients[name].get('/api/billing').status_code==401
        assert browser().post('/api/auth/login',json=dict(username=name,password=old)).status_code==401
        for other in clients:
            if other!=name:
                assert clients[other].get('/api/billing').status_code==200
            clients[other] = sign(other,passwords[other],False)
            assert clients[other].get('/api/billing/revenue').status_code==(200 if other=='demo-admin' else 403)
        business = overview(clients['demo-business'])
        assert business['owner'] and business['subscription']['plan']=='business'
        assert 'team' in business['subscription']['features']


def test_recovery_rejects_non_seeded_users_and_production(isolated,monkeypatch):
    # Even an ordinary registration with a reserved spelling is not a seed.
    ordinary = sign('demo-business',isolated)
    with pytest.raises(SystemExit,match='Choose one'):
        demo.recover_user(billing.demo_schema,'admin')
    with pytest.raises(SystemExit,match='seeded demo owner'):
        recover(monkeypatch,'demo-business',secrets.token_urlsafe(23))
    assert overview(ordinary)['owner']
    monkeypatch.setenv('RENDER','true')
    with pytest.raises(SystemExit,match='loopback'):
        recover(monkeypatch,'demo-business',secrets.token_urlsafe(23))
    monkeypatch.delenv('RENDER')
    demo.configure(billing.demo_schema,migrate=False)


def test_demo_admin_recovery_is_scoped_and_revokes_old_sessions(isolated,monkeypatch):
    schema = billing.demo_schema
    url = os.environ['SDSS_PROFILE_TEST_DATABASE_URL']
    with database.connect() as c:
        c.execute("UPDATE auth_users SET username='demo-admin' WHERE username='admin'")
    admin = sign('demo-admin',isolated,False)
    customer = sign('demo-customer',isolated)
    assert customer.post(start(customer)+'/confirm').status_code==200
    before = overview(customer)
    assert admin.get('/api/billing/revenue').status_code==200

    def recover(first,second):
        database.close_pool()
        monkeypatch.setenv('DATABASE_URL',url)
        prompts = iter([first,second])
        monkeypatch.setattr(demo,'getpass',lambda _:next(prompts))
        demo.recover_admin(schema)

    replacement = secrets.token_urlsafe(27)
    with pytest.raises(SystemExit,match='did not match'):
        recover(replacement,isolated)
    assert admin.get('/api/billing/revenue').status_code==200
    recover(replacement,replacement)
    assert admin.get('/api/billing/revenue').status_code==401
    assert browser().post('/api/auth/login',json=dict(username='demo-admin',password=isolated)).status_code==401
    assert sign('demo-admin',replacement,False).get('/api/billing/revenue').status_code==200
    assert overview(customer)==before
    assert sign('demo-customer',isolated,False).get('/api/billing/revenue').status_code==403
    with database.connect() as c:
        c.execute("UPDATE auth_users SET active=false WHERE username='demo-admin'")
    with pytest.raises(SystemExit,match='Active internal demo-admin not found'):
        recover(replacement,replacement)


def test_registration_tenant_boundaries_and_resource_limits(isolated,monkeypatch):
    monkeypatch.setenv('SDSS_AI_MODE','offline')
    client = sign('first',isolated)
    other = sign('second',isolated)
    data = overview(client)
    assert data['subscription']['plan']=='free' and data['owner']
    assert [(p['amount'],p['projects'],p['suppliers'],p['members']) for p in data['plans']]==[
        (0,2,5,1),(1500,20,50,1),(4900,1000,500,10),(150000,None,None,None)]
    assert client.get('/api/billing/revenue').status_code==403
    assert client.get('/api/auth/users').status_code==403
    assert client.post('/api/billing/checkout',headers={'X-CSRF-Token':'invalid'}).status_code==403
    demo.sample_project(data['subscription']['workspace_id'])
    project = client.get('/api/projects').json()[0]
    base = '/api/projects/'+project['id']
    before = client.get(base+'/rankings')
    assert before.status_code==200 and 'Cedar Works' in before.text
    template = client.post('/api/workspace/templates',json=dict(id=str(uuid4()),name='Private chair template',
        source_project_id=project['id'],expected_source_updated_at=project['updated_at'],
        expected_criteria_revision=1,expected_weight_revision=1,include_weights=True))
    assert template.status_code==201,template.text
    for path in ['/api/projects','/api/search?q=chair']+['/api/workspace/'+p for p in ('suppliers','templates','evaluations','reports')]:
        result = other.get(path)
        assert result.status_code==200 and 'chair' not in result.text and 'Cedar' not in result.text
    assert other.get('/api/workspace/templates/'+template.json()['id']+'/preview?project_id='+project['id']).status_code==404
    for suffix in ('','/suppliers','/criteria','/weights/manual','/matrix','/decisions','/rankings',
                   '/decisions/'+str(uuid4())+'/report','/suppliers/'+str(uuid4())+'/evidence'):
        assert other.get(base+suffix).status_code==404
    assert other.put(base,json={}).status_code==404
    for suffix in ('/weights/ahp','/weights/ai','/sensitivity/scenarios','/decisions/'+str(uuid4())+'/report.pdf'):
        assert client.get(base+suffix).status_code==402
    assert client.post(base+'/sensitivity',json={}).status_code==402
    project_input = dict(id=str(uuid4()),name='Second project',currency='USD')
    assert client.post('/api/projects',json=project_input).status_code==201
    assert client.post('/api/projects',json=project_input).status_code==200
    assert client.post('/api/projects',json={**project_input,'id':str(uuid4())}).status_code==402
    for status in (201,201,402):
        assert client.post(base+'/suppliers',json=dict(id=str(uuid4()),name='Extra')).status_code==status
    assert client.post(start(client)+'/confirm').status_code==200
    assert client.get(base+'/weights/ahp').status_code==200
    assert client.get(base+'/weights/ai').status_code==200
    result = client.post(base+'/weights/ai/suggest',json=dict(id=str(uuid4()),criteria_revision=1,
                          expected_revision=0,priorities='Synthetic exercise',consent=True,expected_mode='offline'))
    assert result.json()['suggestion']['provider']=='Offline simulation' and not result.json()['approved']
    assert client.post('/api/projects',json={**project_input,'id':str(uuid4())}).status_code==201
    assert client.post(base+'/suppliers',json=dict(id=str(uuid4()),name='Extra')).status_code==201
    assert client.post('/api/billing/subscription/downgrade').status_code==200
    assert len(client.get('/api/projects').json())==3 and len(client.get(base+'/suppliers').json())==6
    assert client.get(base+'/rankings').json()['id']==before.json()['id']
    assert client.get(base+'/weights/ahp').status_code==402


def test_live_ai_requires_mode_consent_and_workspace_entitlement(demo_schema,monkeypatch):
    import cloudflare_ai
    monkeypatch.delenv('SDSS_AI_MODE',raising=False)
    demo.seed(demo_schema)
    customer = sign('demo-business',demo_schema,False)
    free = sign('demo-free',demo_schema,False)
    pro = sign('demo-professional',demo_schema,False)
    path = '/api/projects/'+customer.get('/api/projects').json()[0]['id']
    free_path = '/api/projects/'+free.get('/api/projects').json()[0]['id']
    suggest = path+'/weights/ai/suggest'
    explain = '/rankings/recommendation'
    payload = dict(id=str(uuid4()),criteria_revision=1,expected_revision=0,
                   priorities='Cost matters most',consent=True,expected_mode='cloudflare')
    calls = []
    def unavailable(*args,**kwargs):
        calls.append(True)
        raise cloudflare_ai.AIConnectionError('Synthetic timeout. Please retry.')
    monkeypatch.setattr(cloudflare_ai,'generate',unavailable)
    monkeypatch.setattr(cloudflare_ai,'settings',lambda:{})
    assert overview(customer)['ai_mode']=='cloudflare'
    assert not customer.get(path+'/weights/ai').json()['simulation']
    assert browser().post(suggest,json=payload).status_code==401
    assert pro.post(suggest,json=payload).status_code==404
    assert pro.post(path+explain).status_code==404
    assert free.post(free_path+explain).status_code==402
    assert free.post(free_path+'/weights/ai/suggest',json=payload).status_code==402
    assert customer.post(suggest,json={**payload,'consent':False}).status_code==422
    assert customer.post(suggest,json={**payload,'expected_mode':'offline'}).status_code==409
    assert customer.post(suggest,json={**payload,'expected_mode':None}).status_code==409
    assert calls==[]
    before = customer.get(path+'/weights/manual').json()
    assert customer.post(suggest,json=payload).status_code==503
    assert customer.post(path+explain).status_code==422
    customer.headers['X-SDSS-AI-Consent']='cloudflare'
    assert customer.post(path+explain).status_code==503
    assert len(calls)==2
    assert customer.get(path+'/weights/ai').json()['suggestion'] is None
    assert customer.get(path+'/weights/manual').json()==before
    monkeypatch.setenv('SDSS_AI_MODE','offline')
    assert customer.post(suggest,json=payload).status_code==409
    assert customer.post(path+explain).status_code==403
    assert len(calls)==2


def test_checkout_events_invoices_and_admin_metrics(isolated):
    customer = sign('buyer',isolated)
    other = sign('visitor',isolated)
    admin = sign('admin',isolated,False)
    for action,status in [('decline','failed'),('cancel','cancelled')]:
        path = start(customer)
        assert customer.post(path+'/'+action).json()['status']==status
        assert customer.post(path+'/confirm').json()['status']==status
        assert overview(customer)['subscription']['plan']=='free'
    path = start(customer)
    assert other.post(path+'/confirm').status_code==404
    with ThreadPoolExecutor(3) as pool:
        events=list(pool.map(lambda _:customer.post(path+'/confirm'),range(3)))
    assert all(r.status_code==200 and r.json()['status']=='successful' for r in events), [r.status_code for r in events]
    database.close_pool()
    database.open_pool()
    restored = overview(sign('buyer',isolated,False))
    assert restored['subscription']['plan']=='professional' and len(restored['transactions'])==3
    invoice = '/api/billing/invoices/'+str(restored['transactions'][0]['number'])
    assert 'USD 15.00' in customer.get(invoice).text
    assert other.get(invoice).status_code==404
    assert admin.get(invoice).status_code==403
    assert customer.post(start(customer,'business')+'/confirm').status_code==200
    assert customer.post(start(customer,'business','renew')+'/confirm').status_code==200
    assert customer.post('/api/billing/inquiries',json=dict(contact='demo@example.invalid',message='Training inquiry')).status_code==201
    metrics = admin.get('/api/billing/revenue').json()
    assert metrics['customers']==2 and metrics['paying']==1 and metrics['free']==1
    assert metrics['mrr']==4900 and metrics['arr']==58800 and metrics['conversion']==50
    assert metrics['successful']==3 and metrics['total']==11300 and metrics['real_revenue']==0
    assert metrics['monthly'][0]['amount']==11300 and len(metrics['inquiries'])==1
    assert customer.post('/api/billing/subscription/cancel').status_code==200
    assert overview(customer)['subscription']['status']=='cancelled'
    assert admin.get('/api/billing/revenue').json()['mrr']==0
    assert customer.post('/api/billing/subscription/expire').status_code==200
    assert overview(customer)['subscription']['plan']=='free'
    assert admin.get('/api/billing/revenue').json()['expired']==1
    with database.connect() as c:
        assert c.execute('SELECT count(*) n FROM payment_events').fetchone()['n']==5
        assert c.execute('SELECT count(*) n FROM invoices').fetchone()['n']==3


def test_team_permissions_and_isolation(demo_schema):
    demo.seed(demo_schema)
    owner = sign('demo-business',demo_schema,False)
    path = '/api/billing/members'
    invite = dict(username='reviewer',display_name='New reviewer',role='approver',password=demo_schema)
    before = presentation_records()
    assert browser().get(path).status_code==401
    assert overview(owner)['can_manage_team']
    assert owner.get('/api/auth/users').status_code==403
    roster = owner.get(path).json()
    assert roster['owner'] and roster['limit']==10 and len(roster['members'])==1
    original = roster['members'][0]
    assert original['owner'] and not original['editable']
    assert owner.delete(path+'/'+original['id']).status_code==403

    for name in ('demo-free','demo-professional','demo-admin'):
        denied = sign(name,demo_schema,False)
        assert not overview(denied)['can_manage_team']
        assert denied.get(path).status_code in (402,403)
        assert denied.post(path,json=invite).status_code in (402,403)
        assert denied.delete(path+'/'+original['id']).status_code in (402,403)
        assert denied.get('/api/auth/users').status_code==(200 if name=='demo-admin' else 403)

    assert owner.post(path,json={**invite,'role':'administrator'}).status_code==422
    assert owner.post(path,json={**invite,'manage_team':True}).status_code==422
    assert owner.post(path,json=invite).status_code==201
    assert owner.post(path,json=invite).status_code==409
    assert owner.get(path).json()['members'][1]['status']=='Invited'
    member = sign('reviewer',demo_schema,False)
    assert member.get(path).status_code==403
    secret = secrets.token_urlsafe(24)
    changed = member.post('/api/auth/change-password',json=dict(current_password=demo_schema,new_password=secret))
    member.headers['X-CSRF-Token']=changed.json()['csrf_token']
    assert not overview(member)['can_manage_team']
    row = owner.get(path).json()['members'][1]
    assert row['status']=='Active'
    target = path+'/'+row['id']
    grant = dict(role='officer',manage_team=True,expected_updated_at=row['updated_at'])
    assert member.get(path).status_code==403
    assert member.post(path,json=invite).status_code==403
    assert member.patch(target,json=grant).status_code==403
    assert member.delete(target).status_code==403
    assert owner.patch(target,json={**grant,'role':'administrator'}).status_code==422
    assert owner.patch(target,json=grant).status_code==204
    assert owner.patch(target,json=grant).status_code==409
    assert member.get(path).status_code==401
    manager = sign('reviewer',secret,False)
    assert overview(manager)['can_manage_team'] and not overview(manager)['transactions']
    assert manager.post('/api/billing/subscription/cancel').status_code==403
    assert manager.get('/api/auth/users').status_code==403
    assert manager.delete(target).status_code==403
    assert manager.delete(path+'/'+original['id']).status_code==403
    assert manager.post(path,json={**invite,'username':'another'}).status_code==201
    other = manager.get(path).json()['members'][-1]
    other_path = path+'/'+other['id']
    update = {**grant,'expected_updated_at':other['updated_at']}
    assert manager.patch(other_path,json=update).status_code==403
    assert manager.patch(other_path,json={**update,'manage_team':False}).status_code==204
    update['expected_updated_at'] = owner.get(path).json()['members'][-1]['updated_at']
    assert owner.patch(other_path,json=update).status_code==204
    assert manager.delete(other_path).status_code==403
    assert manager.patch(other_path,json={**update,'manage_team':False}).status_code==403
    assert owner.delete(other_path).status_code==204
    assert manager.post(path,json={**invite,'username':'temporary'}).status_code==201
    temp = manager.get(path).json()['members'][-1]
    assert manager.delete(path+'/'+temp['id']).status_code==204
    assert owner.delete(target).status_code==204
    assert manager.get(path).status_code==401
    assert owner.get(path).json()==roster
    after = presentation_records()
    for key in before.keys()-{'users','subscription_history'}:
        assert before[key]==after[key]
    assert all(row in after['users'] for row in before['users'])
    assert after['subscription_history'][:len(before['subscription_history'])]==before['subscription_history']

    outsider = sign('outside',demo_schema)
    outsider.post(start(outsider,'business')+'/confirm')
    assert outsider.post(path,json={**invite,'username':'external'}).status_code==201
    external = outsider.get(path).json()['members'][-1]
    assert owner.get(path).json()==roster
    assert owner.patch(path+'/'+external['id'],json=grant).status_code==404
    assert owner.delete(path+'/'+external['id']).status_code==404
    assert outsider.get(path).json()['members'][-1]==external


def test_team_last_seat_and_downgrade(isolated):
    owner = sign('workspace',isolated)
    owner.post(start(owner,'business')+'/confirm')
    path = '/api/billing/members'
    def invite(index):
        return owner.post(path,json=dict(username=f'person{index}',display_name='Officer',
                                         password=isolated,role='officer')).status_code
    for i in range(8):
        assert invite(i)==201
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(invite,[8,9]))==[201,402]
    rows = owner.get(path).json()['members']
    assert len(rows)==10
    target = path+'/'+rows[1]['id']
    assert owner.delete(target).status_code==204
    assert invite(10)==201
    assert owner.post('/api/billing/subscription/downgrade').status_code==200
    assert not overview(owner)['can_manage_team']
    assert owner.get(path).status_code==402
    assert owner.delete(path+'/'+rows[2]['id']).status_code==402
    assert owner.patch(path+'/'+rows[2]['id'],json=dict(role='approver',manage_team=False,
                       expected_updated_at=rows[2]['updated_at'])).status_code==402
    owner.post(start(owner,'business')+'/confirm')
    assert len(owner.get(path).json()['members'])==10


def test_team_limits_and_clock_expiration(isolated):
    customer = sign('manager',isolated)
    data = dict(username='analyst',display_name='Analyst',password=isolated,role='approver')
    assert customer.post('/api/billing/members',json=data).status_code==402
    customer.post(start(customer,'business')+'/confirm')
    for i in range(9):
        assert customer.post('/api/billing/members',json={**data,'username':'analyst'+str(i)}).status_code==201
    assert customer.post('/api/billing/members',json=data).status_code==402
    member = sign('analyst0',isolated,False)
    changed = member.post('/api/auth/change-password',json=dict(current_password=isolated,new_password=secrets.token_urlsafe(24)))
    member.headers['X-CSRF-Token']=changed.json()['csrf_token']
    assert overview(member)['transactions']==[]
    assert member.post('/api/billing/subscription/cancel').status_code==403
    assert member.post('/api/projects',json={}).status_code==403
    with database.connect() as c:
        c.execute("UPDATE subscriptions SET period_end=now()-interval '1 minute'")
    assert overview(customer)['subscription']['status']=='expired'
    assert member.get('/api/projects').status_code==403


def test_paid_tools_and_historical_approval_survive_downgrade(isolated):
    customer = sign('owner',isolated)
    outsider = sign('outsider',isolated)
    demo.sample_project(overview(customer)['subscription']['workspace_id'])
    project = customer.get('/api/projects').json()[0]
    base = '/api/projects/'+project['id']
    baseline = customer.get(base+'/rankings').json()
    winner = baseline['snapshot']['result']['rows'][0]
    decision_id = str(uuid4())
    decision = dict(id=decision_id,ranking_id=baseline['id'],expected_version=0,
                    action='approve',supplier_id=winner['id'],confirmed=True)
    saved = customer.post(base+'/decisions',json=decision)
    assert saved.status_code==200,saved.text
    path = base+'/decisions/'+decision_id+'/report'
    original = customer.get(path)
    assert original.status_code==200 and winner['name'] in original.text
    assert customer.get(path+'.pdf').status_code==402
    assert customer.post(start(customer,'business')+'/confirm').status_code==200
    assert customer.get(path+'.pdf').content.startswith(b'%PDF')
    assert outsider.get(path).status_code==404 and outsider.get(path+'.pdf').status_code==404
    assert customer.get(base+'/rankings').json()==baseline
    assert customer.post(start(customer,'professional')+'/confirm').status_code==200
    assert customer.post('/api/billing/subscription/downgrade').status_code==200
    assert customer.get(path).json()==original.json()
    assert customer.get(path+'.pdf').status_code==402
    assert customer.get(base+'/rankings').json()==baseline


def test_parallel_capacity_and_stale_checkout(isolated):
    owner = sign('parallel',isolated)
    def create(index):
        return owner.post('/api/projects',json=dict(id=str(uuid4()),name=f'Project {index}',currency='USD')).status_code
    with ThreadPoolExecutor(4) as pool:
        assert sorted(pool.map(create,range(4)))==[201,201,402,402]
    owner.post(start(owner)+'/confirm')
    pending = start(owner,'business')
    assert owner.post('/api/billing/subscription/downgrade').status_code==200
    assert owner.post(pending+'/confirm').json()['status']=='cancelled'
    assert overview(owner)['subscription']['plan']=='free'
