"""Exercise independent processes on the opt-in PostgreSQL demo fixture only."""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import json
import os
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

import pytest

import cloudflare_ai
import database
import demo
from test_billing import demo_schema, sign

pytestmark = pytest.mark.auth_required


def test_inflight_request_and_cross_process_replay(demo_schema, monkeypatch):
    demo.seed(demo_schema)
    customer = sign('demo-business', demo_schema, False)
    other = sign('demo-professional', demo_schema, False)
    project = customer.get('/api/projects').json()[0]['id']
    base = '/api/projects/'+project
    path = base+'/weights/ai/suggest'
    request = dict(id=str(uuid4()), criteria_revision=1, expected_revision=0,
                   expected_mode='cloudflare', priorities='Cost matters', consent=True)
    monkeypatch.delenv('SDSS_AI_MODE', raising=False)
    monkeypatch.setattr(cloudflare_ai,'settings',lambda: {})
    entered, finish = Event(), Event()
    calls = []

    def fixture(*args, **kwargs):
        calls.append(1)
        entered.set()
        assert finish.wait(30)
        return json.dumps(dict(weights=dict(price=60,quality=40),
                               rationales=dict(price='Cost',quality='Quality'),summary='Synthetic'))

    monkeypatch.setattr(cloudflare_ai,'generate',fixture)
    before = customer.get(base+'/weights/manual').json()
    with ThreadPoolExecutor(1) as pool:
        future = pool.submit(customer.post,path,json=request)
        try:
            assert entered.wait(10)
            assert customer.post(path,json={**request,'id':str(uuid4())}).status_code==409
            assert other.post(path,json=request).status_code in (403,404)
            # A separate interpreter cannot see any Python locks in this process.
            # The child's provider stub records and fails any unexpected call.
            code = """
import os, json, sys, billing, cloudflare_ai
from test_billing import sign
billing.demo_schema='synthetic'
cloudflare_ai.settings=lambda: {}
calls=[]
def stub(*a,**kw):
    calls.append(1)
    raise cloudflare_ai.AIConnectionError('unexpected duplicate')
cloudflare_ai.generate=stub
secret,path,request=json.load(sys.stdin)
client=sign('demo-business',secret,False)
print(client.post(path,json=request).status_code,len(calls))
"""
            child = subprocess.run([sys.executable,'-c',code],cwd=Path(__file__).parent,
                                   input=json.dumps([demo_schema,path,request]),text=True,
                                   capture_output=True,timeout=20,check=True)
            assert child.stdout.strip()=='409 0'
        finally:
            finish.set()
        assert future.result().status_code==200
    assert customer.post(path,json=request).status_code==200
    assert customer.post(path,json={**request,'priorities':'Changed'}).status_code==409
    assert len(calls)==1
    assert customer.get(base+'/weights/manual').json()==before
    assert customer.post(path,json={**request,'id':str(uuid4()),'expected_revision':1}).status_code==200
    assert len(calls)==2
    assert customer.get(base+'/weights/manual').json()==before
    print('parent + new UUID + second process: 200/409/409, one upstream call; explicit next revision made call two')


def test_explanation_reservation_released_on_failure(demo_schema, monkeypatch, caplog):
    demo.seed(demo_schema)
    with database.connect() as connection:
        versions=connection.execute('SELECT version FROM sdss_migrations ORDER BY version').fetchall()
        assert [row['version'] for row in versions]==list(range(1,20))
    client=sign('demo-business',demo_schema,False)
    project=client.get('/api/projects').json()[0]['id']
    base='/api/projects/'+project
    path=base+'/rankings/recommendation'
    run=client.get(base+'/rankings').json()
    leader=run['snapshot']['result']['rows'][0]
    saved=client.post(base+'/decisions',json={
        'id':str(uuid4()), 'ranking_id':run['id'], 'expected_version':0,
        'action':'approve', 'supplier_id':leader['id'], 'confirmed':True,
    })
    assert saved.status_code==200
    report=base+'/decisions/'+saved.json()['id']+'/report'
    def evidence():
        records=[]
        for endpoint in (base+'/rankings',base+'/weights/manual',base+'/decisions',report):
            result=client.get(endpoint)
            assert result.status_code==200
            records.append(result.json())
        return records
    before=evidence()
    assert before[1]['approved']
    client.headers['X-SDSS-AI-Consent']='cloudflare'
    monkeypatch.delenv('SDSS_AI_MODE',raising=False)
    monkeypatch.setattr(cloudflare_ai,'settings',lambda: {})
    entered,release=Event(),Event()
    calls=[]
    def outage(*args,**kwargs):
        calls.append(1)
        entered.set()
        assert release.wait(35)
        if len(calls)==1:
            raise cloudflare_ai.AIConnectionError('private-test-marker', code=cloudflare_ai.Failure.TIMEOUT)
        ref=json.loads(args[1][1]['content'])['reason_candidates'][0]['reference']
        return json.dumps({'reason_criteria':[ref]})
    monkeypatch.setattr(cloudflare_ai,'generate',outage)
    with ThreadPoolExecutor(1) as pool:
        first=pool.submit(client.post,path)
        try:
            assert entered.wait(10)
            busy=client.post(path)
            assert busy.status_code==409
            assert busy.headers['X-SSDSS-Error-Code']=='recommendation_busy'
            assert 'in progress' in busy.json()['detail']
            assert busy.headers['X-SSDSS-Request-ID'] in caplog.text
            # Separate interpreter, authenticated session, same workspace, actor and ranking.
            code = """
import json, sys, billing, cloudflare_ai
from test_billing import sign
billing.demo_schema='synthetic'
cloudflare_ai.settings=lambda: {}
calls=[]
def stub(*a,**kw):
    calls.append(1)
    raise cloudflare_ai.AIConnectionError('unexpected duplicate')
cloudflare_ai.generate=stub
secret,path=json.load(sys.stdin)
client=sign('demo-business',secret,False)
r=client.post(path,headers={'X-SDSS-AI-Consent':'cloudflare'})
print(r.status_code,r.headers.get('X-SSDSS-Error-Code'),len(calls))
"""
            child=subprocess.run([sys.executable,'-c',code],cwd=Path(__file__).parent,
                                 input=json.dumps([demo_schema,path]),text=True,
                                 capture_output=True,timeout=25,check=True)
            assert child.stdout.strip()=='409 recommendation_busy 0'
            assert len(calls)==1
        finally:
            release.set()
        failure=first.result()
        assert failure.status_code==503 and 'timed out' in failure.json()['detail']
        assert 'private-test-marker' not in failure.text+caplog.text
        assert 'provider_timeout' in caplog.text and 'recommendation_busy' in caplog.text
        assert failure.headers['X-SSDSS-Request-ID'] != busy.headers['X-SSDSS-Request-ID']
    assert evidence()==before
    retry=client.post(path)
    assert retry.status_code==200 and retry.json()['topsis_score']==leader['score']
    assert len(calls)==2
    assert evidence()==before
    print('explanations: busy 409 in both processes, leader 503, manual retry 200, two calls total')
