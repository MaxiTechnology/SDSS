"""Opt-in real inference on synthetic data. Never attach to a running demonstration."""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
from uuid import uuid4

import demo
from run_billing_journey import server


def run():
    if os.getenv('SDSS_RUN_LIVE_AI_TESTS')!='1' or os.getenv('SDSS_RUN_BROWSER_DATABASE_TESTS')!='1':
        raise SystemExit('Explicit live AI and disposable browser database opt-ins required.')
    for port in (8002,5176):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1',port))
    backend = Path(__file__).resolve().parent
    frontend = backend.parent/'frontend'
    environment = dict(os.environ,SDSS_AI_MODE='cloudflare')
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
            subprocess.run(['node','ai-journey.mjs',*flags],cwd=frontend,timeout=240,check=True,
                           env={**browser_env,'SDSS_BROWSER_TEST_PASSWORD':secret})


if __name__=='__main__':
    run()
