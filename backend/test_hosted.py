"""Deployment guards must fail closed even when a client knows the demo mode name."""
import secrets

import pytest
import hosted
import billing
import database
from fastapi import HTTPException


def test_academic_environment_is_explicit(monkeypatch):
    assert not hosted.requested({})
    monkeypatch.setattr("deployment_config.validate_environment", lambda env: None)
    env = dict(SDSS_HOSTED_DEMO=hosted.MODE, CLOUDFLARE_ACCOUNT_ID=secrets.token_hex(16),
               CLOUDFLARE_API_TOKEN=secrets.token_urlsafe(34))
    assert hosted.requested(env)
    for change in (dict(SDSS_HOSTED_DEMO="true"), dict(SDSS_AI_TRANSPORT="windows"),
                   dict(SDSS_AI_MODE="offline"), dict(SDSS_AI_SETTINGS_FILE="local"),
                   dict(CLOUDFLARE_API_TOKEN=""), dict(CLOUDFLARE_ACCOUNT_ID="")):
        with pytest.raises(RuntimeError):
            hosted.requested({**env, **change})


def test_hosted_flag_cannot_enable_local_registration_or_offline(monkeypatch):
    monkeypatch.setenv('RENDER','true')
    monkeypatch.setenv('SDSS_AI_MODE','offline')
    monkeypatch.setattr(hosted,'enabled',True)
    assert billing.demo_enabled() and not billing.registration_enabled()
    assert billing.ai_mode()=='cloudflare'
    with pytest.raises(HTTPException) as denied:
        hosted.reserve_ai()
    assert denied.value.status_code==403


def test_ai_limits_include_workspace_and_global(monkeypatch):
    monkeypatch.setattr(hosted,'enabled',True)
    calls=[]
    monkeypatch.setattr(hosted,'reserve',calls.append)
    token=database.workspace.set('synthetic')
    try:
        hosted.reserve_ai()
    finally:
        database.workspace.reset(token)
    assert calls==[[('ai:all',100,86400),('ai:daily:synthetic',25,86400),('ai:minute:synthetic',5,60)]]
