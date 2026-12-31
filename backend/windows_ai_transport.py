"""Optional WSL transport through the Windows system proxy. No server or files."""
import io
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
    $client.DefaultRequestHeaders.Authorization = [Net.Http.Headers.AuthenticationHeaderValue]::new('Bearer', $data.token)
    $body = [Net.Http.StringContent]::new($data.body,[Text.Encoding]::UTF8,'application/json')
    $request = [Net.Http.HttpRequestMessage]::new([Net.Http.HttpMethod]::Post,$uri)
    $request.Content = $body
    $timer = [Diagnostics.Stopwatch]::StartNew()
    $response = $client.SendAsync($request,[Net.Http.HttpCompletionOption]::ResponseHeadersRead).GetAwaiter().GetResult()
    [Console]::WriteLine([int]$response.StatusCode)
    # Private pipe only. Read one extra byte so Python rejects truncated JSON.
    $limit = if ($response.IsSuccessStatusCode) { 1048577 } else { 8193 }
    $stream = $response.Content.ReadAsStreamAsync().GetAwaiter().GetResult()
    $bytes = [byte[]]::new($limit)
    $used = 0
    while ($used -lt $limit) {
        $remaining = 30000 - $timer.ElapsedMilliseconds
        $read = $stream.ReadAsync($bytes,$used,($limit - $used))
        if ($remaining -le 0 -or -not $read.Wait([int]$remaining)) { exit 2 }
        $count = $read.GetAwaiter().GetResult()
        if ($count -eq 0) { break }
        $used += $count
    }
    [Console]::OpenStandardOutput().Write($bytes,0,$used)
} catch [System.OperationCanceledException] { exit 2 }
catch { exit 1 }
finally {
    if ($response) { $response.Dispose() }
    if ($client) { $client.Dispose() }
}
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
    status, _, content = result.stdout.partition(b'\n')
    status = status.strip()
    valid_status = len(status) == 3 and status.isdigit() and 100 <= int(status) <= 599
    if valid_status and not 200 <= int(status) < 300:
        # Keep a known rejection status even if reading its optional body failed.
        raise HTTPError('https://api.cloudflare.com', int(status), 'Cloudflare request failed',
                        None, io.BytesIO(content if not result.returncode else b''))
    if result.returncode == 2:
        raise TimeoutError
    if result.returncode or not valid_status:
        raise OSError('Windows HTTPS connection failed.')
    return content
