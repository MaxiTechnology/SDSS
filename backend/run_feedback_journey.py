"""Exercise the built UI against a new, guarded loopback demonstration schema."""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
from uuid import uuid4

import database
import demo
from run_billing_journey import server


def run():
    if os.getenv('SDSS_RUN_BROWSER_DATABASE_TESTS') != '1':
        raise SystemExit('Explicit isolated browser opt-in required.')
    for port in (8002,5176):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1',port))
    backend = Path(__file__).resolve().parent
    frontend = backend.parent / 'frontend'
    schema = 'sdss_demo_' + uuid4().hex
    environment = {**os.environ, 'SDSS_JOURNEY_PORTS':'1'}
    browser_env = {k:v for k,v in os.environ.items()
                   if not k.startswith(('CLOUDFLARE_','SDSS_','DATABASE_','PG'))}
    browser_env['SDSS_JOURNEY_PORTS'] = '1'
    demo.configure(schema, True)
    secret = secrets.token_urlsafe(32)
    demo.seed(secret)
    api = [sys.executable,'demo.py','serve',schema]
    vite = ['node','node_modules/vite/bin/vite.js','preview','--host','127.0.0.1','--port','5176','--strictPort']
    for action, expected in [('submit','New'), ('review','Resolved')]:
        with server(api,backend,8002,environment), server(vite,frontend,5176,browser_env):
            subprocess.run(['node','feedback-journey.mjs',action],cwd=frontend,timeout=140,check=True,
                           env={**browser_env,'SDSS_BROWSER_TEST_PASSWORD':secret})
        with database.connect() as c:
            c.execute("""SELECT set_config('sdss.feedback_actor', id::text, true)
                         FROM auth_users WHERE username='demo-admin'""")
            rows=c.execute("""SELECT f.status,f.rating,f.subject,f.message,u.username,r.username AS reviewer
                FROM feedback f JOIN auth_users u ON u.id=f.user_id
                LEFT JOIN auth_users r ON r.id=f.reviewed_by""").fetchall()
            assert len(rows)==1
            row=rows[0]
            assert row['username']=='synthetic-tester' and row['status']==expected
            assert row['rating']==4 and row['subject']=='Synthetic comparison question'
            assert row['message']=='Can I compare two saved supplier scenarios?'
            assert row['reviewer']==('demo-admin' if action=='review' else None)
        print(f'PostgreSQL verified after process shutdown: exactly one synthetic submission, {expected}.',flush=True)


if __name__ == '__main__':
    run()
