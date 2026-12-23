"""Optional WSL transport through the Windows system proxy. No server or files."""
import json
from pathlib import Path
import subprocess
from urllib.error import HTTPError

POWERSHELL = Path('/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe')
# Static code only. Private request data travels on stdin. The child never
# follows redirects, writes diagnostics to the terminal or changes TLS policy.
_SEND = r"""
$ErrorActionPreference = 'Stop'
try {
    Add-Type -AssemblyName System.Net.Http
    $data = [Console]::In.ReadLine() | ConvertFrom-Json
    $uri = [Uri]$data.url
    if ($uri.Scheme -ne 'https' -or $uri.Host -ne 'api.cloudflare.com') { exit 1 }
    $handler = [Net.Http.HttpClientHandler]::new()
    $handler.AllowAutoRedirect = $false
    $client = [Net.Http.HttpClient]::new($handler)
    $client.Timeout = [TimeSpan]::FromSeconds(30)
    $client.MaxResponseContentBufferSize = 1048576
    $client.DefaultRequestHeaders.Authorization = [Net.Http.Headers.AuthenticationHeaderValue]::new('Bearer', $data.token)
    $body = [Net.Http.StringContent]::new($data.body,[Text.Encoding]::UTF8,'application/json')
    $response = $client.PostAsync($uri,$body).GetAwaiter().GetResult()
    [Console]::WriteLine([int]$response.StatusCode)
    if ($response.IsSuccessStatusCode) {
        $bytes = $response.Content.ReadAsByteArrayAsync().GetAwaiter().GetResult()
        [Console]::OpenStandardOutput().Write($bytes,0,$bytes.Length)
    }
} catch [System.OperationCanceledException] { exit 2 }
catch { exit 1 }
finally { if ($client) { $client.Dispose() } }
"""


def post(request):
    if not POWERSHELL.is_file():
        raise OSError('Windows HTTPS requires WSL.')
    payload = json.dumps({
        'url': request.full_url,
        'token': request.get_header('Authorization').removeprefix('Bearer '),
        'body': request.data.decode('utf-8'),
    },ensure_ascii=True)
    try:
        result = subprocess.run(
            [str(POWERSHELL),'-NoProfile','-NonInteractive','-Command',_SEND],
            input=(payload+'\n').encode('ascii'), stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, timeout=38, check=False,
        )
    except subprocess.TimeoutExpired:
        raise TimeoutError from None
    if result.returncode==2:
        raise TimeoutError
    status, _, content = result.stdout.partition(b'\n')
    if result.returncode or not status.strip().isdigit():
        raise OSError('Windows HTTPS connection failed.')
    if int(status)!=200:
        raise HTTPError('https://api.cloudflare.com',int(status),'Cloudflare request failed',None,None)
    return content
