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


def test_explanation_reservation_released_on_failure(demo_schema, monkeypatch):
    demo.seed(demo_schema)
    client=sign('demo-business',demo_schema,False)
    project=client.get('/api/projects').json()[0]['id']
    path='/api/projects/'+project+'/rankings/recommendation'
    client.headers['X-SDSS-AI-Consent']='cloudflare'
    monkeypatch.delenv('SDSS_AI_MODE',raising=False)
    monkeypatch.setattr(cloudflare_ai,'settings',lambda: {})
    entered,release=Event(),Event()
    calls=[]
    def outage(*args,**kwargs):
        calls.append(1)
        entered.set()
        assert release.wait(20)
        raise cloudflare_ai.AIConnectionError('Synthetic timeout')
    monkeypatch.setattr(cloudflare_ai,'generate',outage)
    with ThreadPoolExecutor(1) as pool:
        first=pool.submit(client.post,path)
        try:
            assert entered.wait(10)
            assert client.post(path).status_code==409
            assert len(calls)==1
        finally:
            release.set()
        assert first.result().status_code==503
    assert client.post(path).status_code==503
    assert len(calls)==2
    print('explanations: concurrent 409, leader 503, explicit retry 503, two calls total')
