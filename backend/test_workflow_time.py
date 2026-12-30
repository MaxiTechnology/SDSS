"""Persisted matrix context compatibility and repeated-hour regression tests."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from zoneinfo import ZoneInfo

import pytest

from app import eligibility_supplier
from test_workflow import fixture, state
from workflow import activity_key, matrix_token, same_instant


@pytest.mark.parametrize('zone,start', [
    ('Europe/Berlin', '2026-03-29T01:00Z'),
    ('Europe/Berlin', '2026-10-25T01:00Z'),
    ('America/New_York', '2026-03-08T07:00Z'),
    ('America/New_York', '2026-11-01T06:00Z'),
    ('Asia/Yekaterinburg', '2026-12-30T20:45Z'),
    ('UTC', '2026-12-30T20:45Z'),
])
def test_original_writer_digest_requires_exact_current_inputs(zone, start):
    boundary = datetime.fromisoformat(start)
    _, suppliers, criteria, weights, *_ = fixture()
    criteria['currency'] = 'USD'
    rows = [dict(id=str(s['id']), revision=i, updated_at=boundary+timedelta(microseconds=i*2-1))
            for i,s in enumerate(suppliers)]
    old_rows = [(s['id'], s['updated_at'].astimezone(ZoneInfo(zone)).isoformat(), s['revision'])
                for s in rows]
    old = sha256(json.dumps([1,'USD',1,old_rows]).encode()).hexdigest()
    local = [{**s,'updated_at':stamp} for s,(_,stamp,_) in zip(rows,old_rows)]
    assert matrix_token(criteria,weights,rows,old) == old
    assert matrix_token(criteria,weights,rows) == matrix_token(criteria,weights,local)
    for change in (dict(revision=7),dict(id='new'),dict(updated_at=boundary)):
        assert matrix_token(criteria, weights, [{**rows[0],**change},rows[1]],old) != old
    assert matrix_token(criteria,weights,rows[::-1],old) != old
    assert matrix_token({**criteria,'revision':2},weights,rows,old) != old
    assert matrix_token(criteria,{**weights,'revision':2},rows,old) != old
    assert matrix_token(criteria,weights,rows,'unverified') != 'unverified'


@pytest.mark.parametrize('zone,first', [
    ('Europe/Berlin','2026-10-25T00:30Z'),
    ('America/New_York','2026-11-01T05:30Z'),
])
def test_fold_invalidates_review_and_activity_is_chronological(zone,first):
    tz = ZoneInfo(zone)
    u = datetime.fromisoformat(first)
    early, late = u.astimezone(tz), (u+timedelta(hours=1)).astimezone(tz)
    assert early.fold == 0 and late.fold == 1 and not same_instant(early,late)
    assert same_instant(u,early) and same_instant(u+timedelta(hours=1),late)
    assert not same_instant(late.replace(tzinfo=None),late)
    values = fixture()
    project, suppliers, criteria, weights, reviews, matrix, run, decision = values
    criteria['configuration']['maximum_price'] = '100'
    supplier = suppliers[0]
    review = dict(criteria_revision=1, revision=1, updated_at=early, reviewer='Synthetic',
                  supplier_updated_at=early, determinations={'currency':'USD','total_price':'50'})
    def check(stamp):
        return eligibility_supplier({**supplier,'updated_at':stamp},review,{**criteria,'currency':'USD'})
    assert check(u)['eligibility']=='eligible'
    assert check(late)['eligibility']=='pending' and check(late)['needs_review']
    assert review['updated_at'] is early
    for item in (project,criteria,weights,matrix):
        item['updated_at']=early.replace(minute=59)
    for item in (run,decision):
        item['created_at']=late.replace(minute=0,fold=1)
    assert state(values)['last_activity_at']==decision['created_at'].isoformat()
    recent=[dict(id=k,last_activity_at=t.isoformat()) for k,t in [
        ('a',early),('b',late),('c',late.astimezone(timezone.utc))]]
    assert [r['id'] for r in sorted(recent,key=activity_key,reverse=True)]==['c','b','a']
