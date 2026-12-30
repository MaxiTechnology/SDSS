"""Private, explicitly initialized academic deployments. No web setup routes."""
import os
from fastapi import HTTPException
import database

MODE = "academic-v1"
enabled = False


def requested(env):
    mode = env.get("SDSS_HOSTED_DEMO", "off")
    if mode == "off":
        return False
    if mode != MODE:
        raise RuntimeError("Unknown hosted demonstration mode.")
    from deployment_config import validate_environment
    validate_environment(env)
    if (env.get("SDSS_AI_MODE", "cloudflare") != "cloudflare"
            or env.get("SDSS_AI_TRANSPORT", "python") != "python"
            or env.get("SDSS_AI_SETTINGS_FILE")):
        raise RuntimeError("Hosted inference requires native Cloudflare HTTPS and backend environment secrets.")
    import cloudflare_ai
    try:
        cloudflare_ai.validate_settings(env.get("CLOUDFLARE_ACCOUNT_ID"), env.get("CLOUDFLARE_API_TOKEN"))
    except cloudflare_ai.AIConnectionError:
        raise RuntimeError("Configure both Cloudflare backend secrets for the academic demo.") from None
    return True


def check_connection(c):
    if not c.pgconn.ssl_in_use or not c.execute("""
        SELECT 1 FROM pg_roles WHERE rolname=current_user AND NOT rolsuper AND NOT rolbypassrls
          AND current_schema()='public' AND current_database()<>'ssdss_ui04_isolated'
          AND to_regclass('presentation_only') IS NULL
        """).fetchone():
        raise RuntimeError("Use a separate TLS database and a restricted role in the public schema.")


def initialize():
    """Operator-only, once, on a dedicated empty database. Never marks an existing installation."""
    if not requested(os.environ):
        raise RuntimeError("Hosted demonstration mode was not requested.")
    with database.connect() as c:
        check_connection(c)
        c.execute('SELECT pg_advisory_xact_lock(73120401)')
        if c.execute("""SELECT 1 FROM pg_class WHERE relnamespace='public'::regnamespace
                       AND relkind IN ('r','p','v','m','f','S') LIMIT 1""").fetchone():
            raise RuntimeError("Hosted initialization requires an empty public schema.")
        database.migrate(c)
        c.execute("""CREATE TABLE public.academic_usage (
            bucket text PRIMARY KEY, started timestamptz NOT NULL DEFAULT now(),
            used integer NOT NULL CHECK(used>=0))""")
        c.execute("INSERT INTO public.academic_usage(bucket,used) VALUES (%s,0)", (MODE,))


def verify(c):
    check_connection(c)
    if not c.execute("SELECT to_regclass('public.academic_usage') AS marker").fetchone()['marker']:
        raise RuntimeError("Dedicated hosted demonstration database required.")
    if not c.execute("""
        SELECT 1 FROM public.academic_usage WHERE bucket=%s AND used=0
        AND (SELECT array_agg(version::int ORDER BY version) FROM sdss_migrations)
             = ARRAY(SELECT generate_series(1,19))
        AND NOT EXISTS (SELECT FROM payment_transactions WHERE provider IS DISTINCT FROM 'demo')
        AND EXISTS (SELECT FROM auth_users WHERE role='administrator' AND active)
        """, (MODE,)).fetchone():
        raise RuntimeError("Hosted schema, payment provider or administrator check failed.")
    for name in ('purchasing_projects','criteria_templates','template_applications','feedback'):
        if not c.execute("""SELECT 1 FROM pg_class WHERE oid=%s::regclass
                            AND relforcerowsecurity AND row_security_active(oid)""",(name,)).fetchone():
            raise RuntimeError("Workspace row security must be enforced.")


def activate():
    global enabled
    enabled = False
    if requested(os.environ):
        with database.connect() as c:
            verify(c)
        enabled = True


def reserve(limits):
    # A single transaction serializes concurrent callers across replicas. A
    # rejected reservation rolls back all increments. No prompts or IPs stored.
    with database.connect() as c:
        for key, maximum, seconds in limits:
            row = c.execute("""
                INSERT INTO public.academic_usage AS u(bucket,used) VALUES (%s,1)
                ON CONFLICT(bucket) DO UPDATE SET
                    started=CASE WHEN u.started<=now()-make_interval(secs=>%s) THEN now() ELSE u.started END,
                    used=CASE WHEN u.started<=now()-make_interval(secs=>%s) THEN 1 ELSE u.used+1 END
                RETURNING used
                """,(key,seconds,seconds)).fetchone()
            if row['used']>maximum:
                raise HTTPException(429,"Academic demo request limit reached. Try again later.",
                                    headers={"Retry-After":str(seconds)})


def reserve_ai():
    if enabled:
        workspace = database.workspace.get()
        if not workspace:
            raise HTTPException(403,"Workspace required.")
        reserve([("ai:all",100,86400), ("ai:daily:"+workspace,25,86400),
                 ("ai:minute:"+workspace,5,60)])
