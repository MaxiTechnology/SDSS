"""Cloudflare connection settings; credentials never enter source or API responses."""
import http.client
import json
import os
import re
import tempfile
import urllib.error
import urllib.request
from enum import StrEnum
from pathlib import Path

MODEL = '@cf/meta/llama-3.3-70b-instruct-fp8-fast'
SETTINGS_FILE = Path(__file__).with_name('ai.local.json')


class Failure(StrEnum):
    REJECTED = 'request_rejected'
    AUTH = 'provider_auth'
    SERVICE = 'provider_service'
    UNAVAILABLE = 'provider_unavailable'
    TIMEOUT = 'provider_timeout'
    RATE_LIMIT = 'provider_rate_limit'
    ENVELOPE = 'provider_envelope'
    SIZE = 'response_size'
    JSON = 'response_json'
    SCHEMA = 'response_schema'
    REFERENCE = 'unsupported_reference'
    DUPLICATE = 'duplicate_reference'
    EVIDENCE = 'insufficient_evidence'
    WEIGHT_FORMAT = 'weight_format'
    WEIGHT_VALUE = 'weight_value'


class AIConnectionError(Exception):
    def __init__(self, message, *, code=Failure.UNAVAILABLE):
        super().__init__(message)
        self.code = code
        self.http_status = None
        self.provider_code = None
        self.hint = None


def validate_settings(account_id, token):
    if not isinstance(account_id,str) or not isinstance(token,str):
        raise AIConnectionError('Check the Cloudflare backend settings.')
    account_id=account_id.strip();token=token.strip()
    if not re.fullmatch(r'[a-fA-F0-9]{32}',account_id):
        raise AIConnectionError('Copy the 32-character Account ID from the Cloudflare REST API page.')
    if not 20<=len(token)<=512 or any(c.isspace() or not 33<=ord(c)<=126 or c=='*' for c in token):
        raise AIConnectionError('Paste the complete API token, without quotes or masked stars.')
    return {'account_id':account_id,'token':token,'model':MODEL}


def settings():
    try:
        if os.environ.get('CLOUDFLARE_ACCOUNT_ID') or os.environ.get('CLOUDFLARE_API_TOKEN'):
            return validate_settings(os.environ.get('CLOUDFLARE_ACCOUNT_ID',''),os.environ.get('CLOUDFLARE_API_TOKEN',''))
        path=Path(os.environ.get('SDSS_AI_SETTINGS_FILE') or SETTINGS_FILE)
        data=json.loads(path.read_text(encoding='utf-8'))
        return validate_settings(data['account_id'],data['token'])
    except (OSError,ValueError,KeyError,TypeError):
        raise AIConnectionError('AI suggestions are currently unavailable. Contact your administrator to configure the AI service, or continue using Manual or AHP weighting.') from None


def unique_json_pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('Duplicate JSON key')
        result[key]=value
    return result


# Only documented Workers AI codes and fixed categories may leave the parser.
ERROR_LIMIT = 8192
WORKERS_CODES = frozenset({
    3003, 3006, 3007, 3008, 3023, 3036, 3039, 3040, 3041, 3042,
    5004, 5005, 5007, 5016, 5018, 5019, 5028, 5035,
})
_HINTS = (
    ("json mode couldn't be met", "json_mode_unmet"),
    ("uniqueitems", "unique_items"), ("minitems", "min_items"),
    ("maxitems", "max_items"), ("additionalproperties", "additional_properties"),
    ("json_schema", "schema"), ("json schema", "schema"),
    ("response_format", "response_format"), ("max_tokens", "token_limit"),
    ("content-type", "content_type"),
)


def _error_fields(error):
    try:
        body = error.read(ERROR_LIMIT + 1)
        if not body:
            return None, 'empty'
        if len(body) > ERROR_LIMIT:
            return None, 'oversize'
        envelope = json.loads(body, object_pairs_hook=unique_json_pairs)
        errors = envelope.get('errors')
        if not isinstance(errors, list) or not errors or not isinstance(errors[0], dict):
            return None, 'unrecognized'
        entry = errors[0]
        code = entry.get('code')
        if type(code) is not int or code not in WORKERS_CODES:
            code = None
        message = entry.get('message')
        text = message[:1024].lower() if isinstance(message, str) else ''
        hint = next((label for phrase, label in _HINTS if phrase in text), None)
        if hint is None and re.search(r'\benum\b', text):
            hint = 'enum'
        return code, hint or 'unrecognized'
    except (ValueError, TypeError, AttributeError, RecursionError, OSError, http.client.HTTPException):
        return None, 'unreadable'


def _http_failure(error):
    status = error.code
    if status in (401, 403):
        code, message = Failure.AUTH, 'Connection rejected. Contact your administrator to check AI access.'
    elif status == 429:
        code, message = Failure.RATE_LIMIT, 'Cloudflare usage limit reached. Try again later.'
    elif status == 408:
        code, message = Failure.TIMEOUT, 'Cloudflare timed out. Your saved work was kept. Please retry.'
    elif 500 <= status <= 599:
        code, message = Failure.SERVICE, 'Cloudflare could not complete the request. Try again later.'
    else:
        code, message = Failure.REJECTED, 'The AI service rejected the request. Contact your administrator.'
    failure = AIConnectionError(message, code=code)
    failure.http_status = status
    with error:
        failure.provider_code, failure.hint = _error_fields(error)
    return failure


class _Connection(http.client.HTTPSConnection):
    def connect(self):
        # The default socket timeout applies separately to every DNS address.
        # Avoid spending the entire browser deadline on dead network routes.
        read_timeout = self.timeout
        self.timeout = 3
        try:
            super().connect()
        finally:
            self.timeout = read_timeout
        self.sock.settimeout(read_timeout)


class _HTTPS(urllib.request.HTTPSHandler):
    def https_open(self, request):
        return self.do_open(_Connection,request)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


_opener = urllib.request.build_opener(_HTTPS(),_NoRedirect())


def generate(config, messages, max_tokens=1024, *, schema=None):
    config=validate_settings(config['account_id'],config['token'])
    payload={'messages':messages,'max_tokens':max_tokens,'temperature':0}
    if schema is not None:
        payload['response_format']={'type':'json_schema','json_schema':schema}
    request=urllib.request.Request(
        f"https://api.cloudflare.com/client/v4/accounts/{config['account_id']}/ai/run/{MODEL}",
        data=json.dumps(payload).encode(),
        headers={'Authorization':'Bearer '+config['token'],'Content-Type':'application/json','User-Agent':'SSDSS/0.1'},method='POST')
    try:
        transport = os.getenv('SDSS_AI_TRANSPORT','python')
        if transport == 'windows':
            from windows_ai_transport import post
            content = post(request)
        elif transport == 'python':
            with _opener.open(request,timeout=25) as response:
                content=response.read(1048577)
        else:
            raise AIConnectionError('Select python or windows for SDSS_AI_TRANSPORT on the backend.')
        if len(content)>1048576:raise AIConnectionError('The AI response was too large. Please retry.', code=Failure.SIZE)
        data=json.loads(content,object_pairs_hook=unique_json_pairs)
        text=data.get('result',{}).get('response')
        # Cloudflare can return JSON output as an object instead of a JSON string.
        if isinstance(text,dict):text=json.dumps(text)
        if data.get('success') is not True or not isinstance(text,str) or not text.strip():
            raise AIConnectionError('The AI service did not return a usable response. Existing settings were kept.', code=Failure.ENVELOPE)
        return text
    except urllib.error.HTTPError as error:
        raise _http_failure(error) from None
    except TimeoutError:
        raise AIConnectionError('Cloudflare timed out. Your saved work was kept. Please retry.', code=Failure.TIMEOUT) from None
    except urllib.error.URLError as error:
        if isinstance(error.reason,TimeoutError):
            raise AIConnectionError('Cloudflare connection timed out. Check the backend network or system proxy, then retry.', code=Failure.TIMEOUT) from None
        raise AIConnectionError('Could not reach Cloudflare. Check your internet connection and try again.') from None
    except OSError:
        raise AIConnectionError('Could not reach Cloudflare. Check your internet connection and try again.') from None
    except (ValueError,AttributeError,TypeError,RecursionError):
        raise AIConnectionError('Cloudflare returned an unexpected response. Please retry.', code=Failure.ENVELOPE) from None


def verify_and_save(account_id, token, target=SETTINGS_FILE):
    config=validate_settings(account_id,token)
    generate(config,[{'role':'user','content':'Reply with OK only. This is a connection check.'}],max_tokens=8)
    descriptor,temporary=tempfile.mkstemp(prefix='ai.local.',suffix='.tmp',dir=target.parent)
    try:
        with os.fdopen(descriptor,'w',encoding='utf-8') as stream:json.dump(config,stream)
        os.replace(temporary,target)
    finally:
        Path(temporary).unlink(missing_ok=True)
