"""Opt-in browser acceptance with an actual API restart. No existing data is reset."""
from contextlib import contextmanager
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
from uuid import uuid4

import demo


@contextmanager
def server(command,cwd,port,environment):
    process = subprocess.Popen(command,cwd=cwd,env=environment,stdout=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if process.poll() is not None:
                raise RuntimeError('Test service stopped before becoming ready.')
            try:
                with urlopen(f'http://127.0.0.1:{port}/api/health',timeout=2) as response:
                    if response.status==200:
                        break
            except OSError:
                time.sleep(.2)
        else:
            raise RuntimeError('Test service did not become ready.')
        yield
    finally:
        process.terminate()
        process.wait(timeout=15)


def run():
    if os.getenv('SDSS_RUN_BROWSER_DATABASE_TESTS')!='1':
        raise SystemExit('Explicit isolated browser opt-in required.')
    for port in (8002,5176):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1',port))
    backend = Path(__file__).resolve().parent
    frontend = backend.parent/'frontend'
    environment = os.environ.copy()
    browser_env = {key:value for key,value in os.environ.items()
                   if not key.startswith(('CLOUDFLARE_','SDSS_','DATABASE_','PG'))}
    environment['SDSS_JOURNEY_PORTS']='1'
    browser_env['SDSS_JOURNEY_PORTS']='1'
    schema = 'sdss_demo_'+uuid4().hex
    demo.configure(schema,True)
    secret = secrets.token_urlsafe(32)
    demo.seed(secret)
    api = [sys.executable,'demo.py','serve',schema]
    vite = ['node','node_modules/vite/bin/vite.js','preview','--host','127.0.0.1','--port','5176','--strictPort']
    for flags in ([],['--resume']):
        with server(api,backend,8002,environment), server(vite,frontend,5176,browser_env):
            subprocess.run(['node','billing-journey.mjs',*flags],cwd=frontend,timeout=140,check=True,
                           env={**browser_env,'SDSS_BROWSER_TEST_PASSWORD':secret})
    print('Billing browser journey and post-restart verification passed.')


if __name__=='__main__':
    run()
