"""Offline contract parity tests. Both network boundaries are replaced before generation."""
import io
import json
import subprocess
from pathlib import Path
from urllib.error import HTTPError

import pytest

import cloudflare_ai as ai
import recommendation
import windows_ai_transport as windows
from test_cloudflare_ai import ACCOUNT, TOKEN
from test_recommendation_reliability import ranking


@pytest.fixture(params=['python', 'windows'])
def exchange(request, monkeypatch):
    transport = request.param
    monkeypatch.setenv('SDSS_AI_TRANSPORT', transport)
    monkeypatch.setattr(ai, 'settings', lambda: ai.validate_settings(ACCOUNT, TOKEN))
    monkeypatch.setattr(windows, 'POWERSHELL', Path(__file__))
    url = f'https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/ai/run/{ai.MODEL}'

    def run(status, body):
        calls = []

        def native(req, timeout):
            assert transport == 'python' and timeout == 25
            assert req.full_url == url and req.get_method() == 'POST'
            assert req.get_header('Content-type') == 'application/json'
            assert req.get_header('Authorization') == 'Bearer ' + TOKEN
            calls.append(req.data)
            if status is None:
                raise TimeoutError(TOKEN)
            if status != 200:
                raise HTTPError(url, status, TOKEN, None, io.BytesIO(body))
            return io.BytesIO(body)

        def bridge(args, **options):
            assert transport == 'windows' and options['stderr'] == subprocess.DEVNULL
            assert TOKEN not in ' '.join(args) and ACCOUNT not in ' '.join(args)
            data = json.loads(options['input'])
            assert data['url'] == url and data['token'] == TOKEN
            calls.append(data['body'].encode('utf-8'))
            if status is None:
                return subprocess.CompletedProcess(args, 2, b'')
            return subprocess.CompletedProcess(args, 0, f'{status}\r\n'.encode() + body)

        monkeypatch.setattr(ai._opener, 'open', native)
        monkeypatch.setattr(windows.subprocess, 'run', bridge)
        try:
            return recommendation.generate_recommendation({}, ranking(), [])[0]
        finally:
            assert len(calls) == 1
            payload = json.loads(calls[0], object_pairs_hook=ai.unique_json_pairs)
            assert payload['response_format'] == {
                'type': 'json_schema', 'json_schema': {
                    'type': 'object', 'required': ['reason_criteria'],
                    'properties': {'reason_criteria': {'type': 'array', 'items': {'type': 'string'}}},
                },
            }
            assert [m['role'] for m in payload['messages']] == ['system', 'user']
            assert json.loads(payload['messages'][1]['content']) == {
                'reason_candidates': [{'reference': 'C1', 'weight_percent': '60.00'}],
                'sensitivity_scenarios': [],
            }
            assert payload['max_tokens'] == 500 and payload['temperature'] == 0
            assert 'stream' not in payload and TOKEN.encode() not in calls[0]

    return run


def test_structured_success(exchange):
    result = exchange(200, b'{"success":true,"result":{"response":{"reason_criteria":["C1"]}}}')
    assert result.supplier_reference == 'S1'
    assert len(result.key_reasons) == 1 and 'lower Price' in result.key_reasons[0]


@pytest.mark.parametrize('status,body,category,number,hint', [
    (400, b'{"errors":[{"code":3003,"message":"private-marker missing body"}]}',
     ai.Failure.REJECTED, 3003, 'unrecognized'),
    (400, b'{"errors":[{"code":999999,"message":"private-marker invalid JSON Schema uniqueItems"}]}',
     ai.Failure.REJECTED, None, 'unique_items'),
    (400, b'{"errors":[{"code":"private-marker","message":"JSON Mode couldn\'t be met"}]}',
     ai.Failure.REJECTED, None, 'json_mode_unmet'),
    (400, b'', ai.Failure.REJECTED, None, 'empty'),
    (400, b'not-json private-marker', ai.Failure.REJECTED, None, 'unreadable'),
    (400, b'{"errors":[],"errors":[{"code":3003}]}', ai.Failure.REJECTED, None, 'unreadable'),
    (400, b'{"errors":[{"code":3003}]}' + b' ' * ai.ERROR_LIMIT, ai.Failure.REJECTED, None, 'oversize'),
    (401, b'', ai.Failure.AUTH, None, 'empty'),
    (403, b'{"errors":[{"code":5018}]}', ai.Failure.AUTH, 5018, 'unrecognized'),
    (429, b'{"errors":[{"code":3036}]}', ai.Failure.RATE_LIMIT, 3036, 'unrecognized'),
    (500, b'', ai.Failure.SERVICE, None, 'empty'),
    (503, b'private-marker', ai.Failure.SERVICE, None, 'unreadable'),
    (599, b'{}', ai.Failure.SERVICE, None, 'unrecognized'),
    (408, b'', ai.Failure.TIMEOUT, None, 'empty'),
    (None, b'', ai.Failure.TIMEOUT, None, None),
    (200, b'private-marker', ai.Failure.ENVELOPE, None, None),
    (200, b'{"success":true,"result":{"response":{"reason_criteria":["C2"]}}}',
     ai.Failure.REFERENCE, None, None),
    (200, b'{"success":true,"result":{"response":{"reason_criteria":["C1"],"claim":"private-marker"}}}',
     ai.Failure.SCHEMA, None, None),
], ids=['structured','unsupported-keyword','mode','empty','malformed','duplicate','oversize',
        'unauthorized','forbidden','quota','internal','unavailable','upper-5xx','http-timeout',
        'timeout','invalid-success','false-evidence','extra-claim'])
def test_private_failure(exchange, status, body, category, number, hint):
    with pytest.raises(ai.AIConnectionError) as caught:
        exchange(status, body)
    error = caught.value
    assert error.code is category
    assert error.http_status == (None if status == 200 else status)
    assert (error.provider_code, error.hint) == (number, hint)
    for marker in ('private-marker', TOKEN, ACCOUNT):
        assert marker not in str(error) + repr(vars(error))
