import json
from pathlib import Path
import urllib.error
import pytest
import cloudflare_ai as ai

ACCOUNT='a'*32
TOKEN='synthetic-token-not-a-real-credential'


def test_private_file_override_and_timeout(tmp_path,monkeypatch):
    for key in ('CLOUDFLARE_API_TOKEN','CLOUDFLARE_ACCOUNT_ID'):
        monkeypatch.delenv(key,raising=False)
    target=tmp_path/'ai.local.json'
    monkeypatch.setenv('SDSS_AI_SETTINGS_FILE',str(target))
    with pytest.raises(ai.AIConnectionError,match='unavailable'):
        ai.settings()
    target.write_text(json.dumps({'account_id':ACCOUNT,'token':TOKEN}))
    config=ai.settings()
    assert config['model']==ai.MODEL
    def timeout(*args,**kwargs):
        raise TimeoutError(TOKEN)
    monkeypatch.setattr(ai._opener,'open',timeout)
    with pytest.raises(ai.AIConnectionError,match='timed out') as exc:
        ai.generate(config,[])
    assert TOKEN not in str(exc.value)
    monkeypatch.setenv('CLOUDFLARE_API_TOKEN','malformed')
    with pytest.raises(ai.AIConnectionError):
        ai.settings()


def test_validation_and_fixed_endpoint():
    assert ai.validate_settings(' '+ACCOUNT+' ',TOKEN)['model']==ai.MODEL
    for account,token in [('https://example.com',TOKEN),('a'*31,TOKEN),(ACCOUNT,'*****'),(ACCOUNT,'bad\nheader token that is long')]:
        with pytest.raises(ai.AIConnectionError):ai.validate_settings(account,token)


def test_verified_save_and_failure_keep_previous_credentials(tmp_path,monkeypatch):
    target=tmp_path/'ai.local.json';target.write_text('previous settings',encoding='utf-8')
    seen=[]
    def verify(config,messages,max_tokens):
        seen.append((config,messages,max_tokens));return 'OK'
    monkeypatch.setattr(ai,'generate',verify)
    ai.verify_and_save(ACCOUNT,TOKEN,target)
    assert json.loads(target.read_text())['token']==TOKEN
    assert seen[0][2]==8 and 'connection check' in seen[0][1][0]['content']
    before=target.read_bytes()
    def reject(*args,**kwargs):raise ai.AIConnectionError('Connection rejected.')
    monkeypatch.setattr(ai,'generate',reject)
    with pytest.raises(ai.AIConnectionError):ai.verify_and_save(ACCOUNT,'new-synthetic-token-not-real',target)
    assert target.read_bytes()==before and not list(tmp_path.glob('*.tmp'))


def test_transport_payload_and_private_errors(monkeypatch):
    class Reply:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,limit):return b'{"success":true,"result":{"response":"OK"}}'
    def send(request,timeout):
        assert request.full_url==f'https://api.cloudflare.com/client/v4/accounts/{ACCOUNT}/ai/run/{ai.MODEL}'
        assert request.get_header('Authorization')=='Bearer '+TOKEN
        assert json.loads(request.data)['max_tokens']==8 and timeout==25
        return Reply()
    monkeypatch.setattr(ai._opener,'open',send)
    assert ai.generate(ai.validate_settings(ACCOUNT,TOKEN),[{'role':'user','content':'Check'}],8)=='OK'
    for status,expected in [(403,'Connection rejected'),(429,'usage limit'),(500,'could not complete')]:
        def fail(*args,**kwargs):raise urllib.error.HTTPError('https://api.cloudflare.com',status,TOKEN,None,None)
        monkeypatch.setattr(ai._opener,'open',fail)
        with pytest.raises(ai.AIConnectionError,match=expected) as error:ai.generate(ai.validate_settings(ACCOUNT,TOKEN),[])
        assert TOKEN not in str(error.value)


def test_malformed_response_is_private(monkeypatch):
    class Reply:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,limit):return ('broken '+TOKEN).encode()
    monkeypatch.setattr(ai._opener,'open',lambda *args,**kwargs:Reply())
    with pytest.raises(ai.AIConnectionError) as error:ai.generate(ai.validate_settings(ACCOUNT,TOKEN),[])
    assert TOKEN not in str(error.value)



def test_structured_response_object_is_preserved_for_schema_validation(monkeypatch):
    expected={'weights':{'x':60,'y':40},'rationales':{'x':'Cost','y':'Quality'},'summary':'Balance'}
    class Reply:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def read(self,limit):return json.dumps({'success':True,'result':{'response':expected}}).encode()
    monkeypatch.setattr(ai._opener,'open',lambda *args,**kwargs:Reply())
    assert json.loads(ai.generate(ai.validate_settings(ACCOUNT,TOKEN),[]))==expected



def test_duplicate_keys_rejected_even_for_structured_output():
    with pytest.raises(ValueError):json.loads('{"weights":{"x":20,"x":60,"y":40}}',object_pairs_hook=ai.unique_json_pairs)


def test_windows_transport_keeps_private_request_off_command_line(monkeypatch):
    import windows_ai_transport as transport
    import subprocess
    monkeypatch.setenv('SDSS_AI_TRANSPORT','windows')
    monkeypatch.setattr(transport,'POWERSHELL',Path(__file__))
    def fake_send(args,**options):
        assert TOKEN not in ' '.join(args) and ACCOUNT not in ' '.join(args)
        assert json.loads(options['input'])['token']==TOKEN
        assert options['stderr']==subprocess.DEVNULL
        return subprocess.CompletedProcess(args,0,b'200\r\n{"success":true,"result":{"response":"OK"}}')
    monkeypatch.setattr(subprocess,'run',fake_send)
    assert ai.generate(ai.validate_settings(ACCOUNT,TOKEN),[])=='OK'
