"""Synthetic tests use only the explicit loopback demo fixture."""
from concurrent.futures import ThreadPoolExecutor
import secrets
from uuid import uuid4

import pytest
from pydantic import ValidationError

import database
import demo
from feedback import Submission
from test_billing import browser, sign, demo_schema, isolated, overview

pytestmark = pytest.mark.auth_required
QUEUE = '/api/admin/feedback'
SEND = '/api/feedback'


def entry(**kwargs):
    return dict(dict(request_id=str(uuid4()), category='Question', subject='Synthetic question',
                     message='Can I compare these offers?', rating=4), **kwargs)


@pytest.mark.parametrize('bad', [
    dict(subject='   '), dict(subject='a'*121), dict(message='short'),
    dict(message='x'*4001), dict(message='null character\x00 here'), dict(category='sales'),
    dict(rating=0), dict(rating=6), dict(rating=True), dict(rating=1.5), dict(rating='4'),
    dict(workspace_id=str(uuid4())), dict(status='Resolved'), dict(user_id=str(uuid4())),
])
def test_feedback_validation(bad):
    with pytest.raises(ValidationError):
        Submission(**entry(**bad))


def test_feedback_permissions():
    assert browser().post(SEND,json=entry()).status_code == 401
    assert browser().get(QUEUE).status_code == 401


def test_registration_and_login_errors(isolated):
    payload = dict(username='local-review', display_name='Synthetic review', password=isolated)
    assert browser().post('/api/auth/register',json={**payload,'password':'short'}).status_code == 422
    client = sign('local-review', isolated)
    assert overview(client)['subscription']['plan'] == 'free'
    assert browser().post('/api/auth/register',json=payload).status_code == 409
    assert client.post('/api/auth/logout').status_code == 204
    assert client.get('/api/projects').status_code == 401
    assert browser().post('/api/auth/login',json=dict(username='local-review',password='invalid')).status_code == 401
    assert sign('local-review', isolated, False).get('/api/projects').status_code == 200


def test_receipt_isolation_review_and_replay(isolated):
    admin = sign('admin', isolated, False)
    first, other = sign('sender', isolated), sign('other', isolated)
    assert admin.get(QUEUE).json()['summary']['average'] is None
    data = entry(message="<script>alert(1)</script> 100% ' OR 1=1 --")
    assert first.post(SEND,json=data,headers={'X-CSRF-Token':'invalid'}).status_code == 403
    assert first.post(SEND,json=data,headers={'Origin':'https://example.invalid'}).status_code == 403
    assert first.post(SEND,json=entry(rating=9)).status_code == 422
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: first.post(SEND,json=data), range(2)))
    assert [r.status_code for r in results] == [201,201]
    assert results[0].json() == results[1].json()
    assert first.post(SEND,json={**data,'subject':'Different'}).status_code == 409
    ref = results[0].json()['id']
    detail = QUEUE+'/'+ref
    for customer in (first, other):
        assert customer.get(QUEUE).status_code == 403
        assert customer.get(detail).status_code == 403
        assert customer.patch(detail,json={}).status_code == 403
        assert customer.get(SEND+'/'+ref).status_code == 404
    with database.connect() as c:
        database.migrate(c)
        database.migrate(c)
        assert c.execute("SELECT count(*) n FROM sdss_migrations WHERE version=19").fetchone()['n'] == 1
        assert c.execute("SELECT row_security_active('feedback') AS ok").fetchone()['ok']
        assert not c.execute('SELECT id FROM feedback').fetchall()
        for client, expected in [(other,0),(first,1)]:
            user = client.get('/api/auth/session').json()['user']
            c.execute("SELECT set_config('sdss.workspace',%s,true), set_config('sdss.feedback_actor',%s,true)",
                      (user['workspace_id'],user['id']))
            rows = c.execute('SELECT message FROM feedback WHERE id=%s',(ref,)).fetchall()
            assert len(rows) == expected
            if rows:
                assert rows[0]['message'] == data['message']
    assert other.post(SEND,json=entry(rating=None)).status_code == 201
    assert admin.get(QUEUE,params={'q':"100% ' OR"}).json()['count'] == 1
    assert admin.get(QUEUE,params={'q':ref}).json()['count'] == 1
    assert admin.get(QUEUE,params={'category':'Bug Report'}).json()['count'] == 0
    assert admin.get(QUEUE+'/'+str(uuid4())).status_code == 404
    row = admin.get(detail).json()
    assert row['message'] == data['message'] and row['username'] == 'sender'
    old = dict(status='Under Review',expected_updated_at=row['updated_at'])
    assert admin.patch(detail,json=old,headers={'X-CSRF-Token':''}).status_code == 403
    assert admin.patch(detail,json={**old,'status':'Invalid'}).status_code == 422
    assert admin.patch(detail,json=old).status_code == 200
    assert admin.patch(detail,json=old).status_code == 409
    row = admin.get(detail).json()
    assert row['reviewer']=='admin' and row['reviewed_at']
    assert admin.patch(detail,json=dict(status='Resolved',expected_updated_at=row['updated_at'])).status_code==200
    response = admin.get(QUEUE,params={'status':'Resolved'}).json()
    assert response['count']==1
    summary = response['summary']
    assert float(summary.pop('average')) == 4
    assert summary == dict(total=2,new=1,reviewed=1,resolved=1,rated=1)


def test_all_plans_and_delegated_manager(demo_schema):
    demo.seed(demo_schema)
    for plan in ('free','professional','business'):
        owner = sign('demo-'+plan,demo_schema,False)
        assert owner.post(SEND,json=entry()).status_code==201
        assert owner.get(QUEUE).status_code==403
    path = '/api/billing/members'
    invite = dict(username='agent',display_name='Synthetic agent',role='approver',password=demo_schema)
    assert owner.post(path,json=invite).status_code==201
    member = sign('agent',demo_schema,False)
    assert member.post(SEND,json=entry()).status_code==403
    secret = secrets.token_urlsafe(24)
    result = member.post('/api/auth/change-password',json=dict(current_password=demo_schema,new_password=secret))
    member.headers['X-CSRF-Token']=result.json()['csrf_token']
    assert member.post(SEND,json=entry()).status_code==201
    row = owner.get(path).json()['members'][1]
    grant = dict(role='officer',manage_team=True,expected_updated_at=row['updated_at'])
    assert owner.patch(path+'/'+row['id'],json=grant).status_code==204
    manager = sign('agent',secret,False)
    assert overview(manager)['can_manage_team']
    assert manager.post(SEND,json=entry()).status_code==201
    assert manager.get(QUEUE).status_code==403


def test_rate_and_pagination(isolated):
    admin = sign('admin',isolated,False)
    for n in range(3):
        sender = sign('person-'+str(n),isolated)
        payloads=[entry(rating=i+1) for i in range(5)]
        for payload in payloads:
            assert sender.post(SEND,json=payload).status_code==201
        assert sender.post(SEND,json=entry()).status_code==429
        assert sender.post(SEND,json=payloads[-1]).status_code==201
    page = admin.get(QUEUE,params={'page':2}).json()
    assert page['count']==15 and len(page['items'])==5
    assert float(page['summary']['average'])==3
