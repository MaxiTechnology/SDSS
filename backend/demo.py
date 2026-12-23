"""Local-only presentation launcher. Reset creates a new schema and never drops data."""
import argparse
from getpass import GetPassWarning, getpass
import os
import re
import warnings
from uuid import uuid4

import database
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
import auth
import billing
import subscriptions

PATTERN = r'sdss_demo_[0-9a-f]{32}'
DEMO_USERS = ('demo-free', 'demo-professional', 'demo-business', 'demo-admin')


def configure(schema, create=False, *, migrate=True):
    if not re.fullmatch(PATTERN,schema):
        raise SystemExit('Use the isolated schema name printed during reset.')
    config = conninfo_to_dict(os.environ.get('DATABASE_URL',''))
    if (config.get('host')!='127.0.0.1' or config.get('dbname')!='ssdss_ui04_isolated'
            or config.get('hostaddr') or config.get('service') or config.get('options')
            or os.getenv('RENDER') or auth.secure_cookie()):
        raise SystemExit('Use a loopback ssdss_ui04_isolated database and local HTTP origins only.')
    os.environ['DATABASE_URL'] = make_conninfo(**config,options=f'-csearch_path={schema} -cTimezone=UTC')
    with database.connect() as c:
        if not c.execute("""SELECT 1 FROM pg_roles WHERE rolname=current_user AND NOT rolsuper
                AND NOT rolbypassrls AND inet_server_addr()='127.0.0.1' AND current_database()='ssdss_ui04_isolated'""").fetchone():
            raise SystemExit('A local, non-privileged database role with row security is required.')
        if create:
            c.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
            c.execute("CREATE TABLE presentation_only (created_at timestamptz DEFAULT now())")
        if not c.execute("""SELECT 1 WHERE current_schema()=%s AND to_regclass('presentation_only') IS NOT NULL""",
                         (schema,)).fetchone():
            raise SystemExit('This is not a dedicated demonstration schema.')
        if migrate:
            database.migrate(c)
        if not all(c.execute('SELECT row_security_active(%s::regclass) AS ok',(table,)).fetchone()['ok']
                   for table in ('purchasing_projects','criteria_templates','template_applications')):
            raise SystemExit('Row security unavailable.')
    billing.demo_schema = schema


def new_password(label):
    """Never allow getpass to fall back to echoing the secret on a pipe."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter('error', GetPassWarning)
            secret = auth.password(getpass(f'{label} (15–128 characters): '))
            if getpass('Confirm password: ') != secret:
                raise SystemExit('Passwords did not match. Nothing was changed.')
            return secret
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except (EOFError, GetPassWarning, KeyboardInterrupt):
        raise SystemExit('Use an interactive terminal. Nothing was changed.') from None


def recovery_account(c, schema, username, *, lock=False):
    # seed() inserts each customer's original checkout in the same transaction
    # as the workspace. An ordinary signup has no such checkout. Never rely on
    # the current plan, which can legitimately change after the presentation.
    row = c.execute("""
        SELECT u.id,u.updated_at,u.workspace_id,u.role,u.password_hash
        FROM auth_users u JOIN workspaces w ON w.id=u.workspace_id
        WHERE current_schema()=%s AND u.username=%s AND u.active AND (
            (u.username='demo-admin' AND u.role='administrator' AND w.id=%s)
            OR (u.username<>'demo-admin' AND u.role='officer' AND w.owner_id=u.id
                AND w.id<>%s AND EXISTS (
                    SELECT FROM payment_transactions t WHERE t.workspace_id=w.id
                    AND t.provider='demo' AND t.revision=1 AND t.created_at=w.created_at
                ))
        )
        """ + (' FOR UPDATE OF u,w' if lock else ''),
        (schema,username,subscriptions.INTERNAL,subscriptions.INTERNAL)).fetchone()
    if not row:
        target = 'internal demo-admin' if username=='demo-admin' else 'seeded demo owner'
        raise SystemExit(f'Active {target} not found. No accounts changed.')
    return row


def recover_user(schema, username):
    """Local operator recovery only. No HTTP entry point or account creation."""
    if username not in DEMO_USERS:
        raise SystemExit('Choose one of: '+', '.join(DEMO_USERS))
    configure(schema, migrate=False)
    if not billing.demo_enabled():
        raise SystemExit('Recovery requires a local presentation.')
    with database.connect() as c:
        account = recovery_account(c,schema,username)
    print('Presentation',schema)
    print(f'Only {username} will change. Its existing sessions will end.')
    secret = new_password(f'New private password for {username}')
    if auth.verify_password(account['password_hash'],secret):
        raise SystemExit('Choose a different password. Nothing was changed.')
    encoded = auth.HASHER.hash(secret)
    key = auth.token_hash('account:'+username)
    with database.connect() as c:
        # Match login_attempt's lock ordering before changing the account limit.
        c.execute('SELECT pg_advisory_xact_lock(hashtext(%s))',('sdss-login:'+key,))
        current = recovery_account(c,schema,username,lock=True)
        if current != account:
            raise SystemExit('Account changed while entering the password. Retry recovery.')
        saved = c.execute("""UPDATE auth_users SET password_hash=%s,must_change=false,
                             updated_at=clock_timestamp() WHERE id=%s RETURNING password_hash""",
                          (encoded,account['id'])).fetchone()
        if not auth.verify_password(saved['password_hash'],secret):
            raise SystemExit('Password verification failed. Recovery rolled back.')
        c.execute('DELETE FROM auth_sessions WHERE user_id=%s',(account['id'],))
        # Shared IP throttles and all other accounts' limits remain intact.
        c.execute('DELETE FROM auth_login_limits WHERE key IN (%s,%s)',
                  (key,auth.token_hash('password-change:'+str(account['id']))))
    page = 'revenue' if username=='demo-admin' else 'subscription'
    print(f'Password verified and saved. Sign in as {username} at http://127.0.0.1:5175/#/{page}')


def recover_admin(schema):
    recover_user(schema,'demo-admin')


def sample_suggestion(context):
    """Offline example for exercising the existing validation and human approval path."""
    import ai_weighting
    import json
    ids = [item['id'] for item in context['criteria']]
    share,extra = divmod(10000,len(ids))
    weights = {}
    for index,key in enumerate(ids):
        whole,fraction = divmod(share + int(index<extra),100)
        weights[key] = f'{whole}.{fraction:02d}'
    example = dict(weights=weights,rationales={key:'Equal share for workflow demonstration only.' for key in ids},
                   summary='Offline fixture. No model was called. Priority notes did not affect this example.')
    return {**ai_weighting.parse_suggestion(json.dumps(example),ids),
            'provider':'Offline simulation','model':'equal-share fixture'}


def sample_project(workspace):
    import app
    from fastapi import Response
    token = database.workspace.set(str(workspace))
    with database.connect() as c:
        owner = c.execute('SELECT u.* FROM auth_users u JOIN workspaces w ON w.owner_id=u.id WHERE w.id=%s',
                          (workspace,)).fetchone()
    actor = auth._actor.set(auth.public_user(owner))
    try:
        project = uuid4()
        app.create_project(app.ProjectInput(id=project,name='Demo · Office chairs',currency='USD'),Response())
        entries = {}
        for name,cost,quality in [('Cedar Works',110,95),('Pine Studio',130,85),('Elm Design',105,80)]:
            supplier = uuid4()
            app.add_supplier(project,app.SupplierInput(id=supplier,name=name),Response())
            entries[str(supplier)] = dict(price=str(cost),quality=str(quality))
        app.save_criteria(project,app.CriteriaSave(expected_revision=0,criteria=[
            dict(id='price',name='Price',unit='USD',direction='cost'),
            dict(id='quality',name='Quality',unit='points',direction='benefit')]))
        app.save_manual_weights(project,app.ManualWeightsSave(weights=dict(price='50',quality='50'),
            approved=True,expected_revision=0,criteria_revision=1))
        context = app.get_matrix(project)['context']
        app.save_matrix(project,app.MatrixSave(context=context,entries=entries,expected_revision=0))
        app.create_ranking(project,app.RankingRequest(context=context,matrix_revision=1))
    finally:
        auth._actor.reset(actor)
        database.workspace.reset(token)


def seed(secret):
    auth.bootstrap_administrator('demo-admin','Demo Administrator',secret)
    for plan in ('free','professional','business'):
        with database.connect() as c:
            row = billing.create_customer(c,billing.Registration(username='demo-'+plan,
                display_name='Demo '+plan.title(),password=secret))
            workspace = row['workspace_id']
            tx = subscriptions.checkout(c,workspace,uuid4(),'professional' if plan=='free' else plan,'change')
            outcome = subscriptions.DemoProvider().outcome('decline' if plan=='free' else 'confirm')
            subscriptions.settle(c,workspace,row['id'],tx['id'],outcome)
        sample_project(workspace)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['reset','serve','recover-admin','recover-user'])
    parser.add_argument('schema',nargs='?')
    parser.add_argument('username',nargs='?')
    args = parser.parse_args()
    if args.command=='recover-user':
        recover_user(args.schema or '',args.username)
    elif args.username is not None:
        parser.error('Only recover-user takes a username.')
    elif args.command=='recover-admin':
        recover_admin(args.schema or '')
    elif args.command=='reset':
        secret = new_password('Initial password for demo-admin and the three demo customers')
        schema = 'sdss_demo_'+uuid4().hex
        configure(schema,create=True)
        seed(secret)
        print('Start or resume this presentation with: python demo.py serve',schema)
    else:
        import uvicorn
        if os.getenv('SDSS_AI_MODE','cloudflare') not in ('cloudflare','offline'):
            raise SystemExit('Choose cloudflare or offline for SDSS_AI_MODE.')
        configure(args.schema or '')
        print('AI mode:',billing.ai_mode(),flush=True)
        journey = os.getenv('SDSS_RUN_BROWSER_DATABASE_TESTS')=='1' and os.getenv('SDSS_JOURNEY_PORTS')=='1'
        port = 8002 if journey else 8000
        if journey:
            os.environ['SDSS_ALLOWED_ORIGINS']='http://127.0.0.1:5176,http://127.0.0.1:8002'
        else:
            os.environ['SDSS_ALLOWED_ORIGINS']='http://127.0.0.1:5173,http://127.0.0.1:5175,http://127.0.0.1:8000'
        uvicorn.run('app:app',host='127.0.0.1',port=port,proxy_headers=False,access_log=False)
