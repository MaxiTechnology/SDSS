"""Authenticated billing API. The isolated local launcher is the only simulator entry point."""
import os
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field, StrictBool, field_validator

import auth
import database
import subscriptions as service
import hosted

router = APIRouter()
demo_schema = None


def registration_enabled():
    return bool(demo_schema and not auth.secure_cookie() and not os.getenv('RENDER'))


def demo_enabled():
    return registration_enabled() or hosted.enabled


def ai_mode():
    # Simulated payments do not imply simulated inference.
    if registration_enabled() and os.getenv('SDSS_AI_MODE') == 'offline':
        return 'offline'
    return 'cloudflare'


def require_demo():
    if not demo_enabled():
        raise HTTPException(403,'Available only in an authorized demonstration.')


def require_owner():
    require_demo()
    if not auth.actor()['owner']:
        raise HTTPException(403,'Only the workspace owner can manage billing.')
    return database.workspace.get()


def authorize_resource(request, user):
    workspace = user['workspace_id']
    internal = workspace == service.INTERNAL
    project = request.path_params.get('project_id')
    if internal and not project:
        return
    if not internal:
        require_demo()
    with database.connect() as c:
        sub = None if internal else service.subscription(c,workspace)
        if not internal and not user['owner'] and 'team' not in sub['features']:
            raise HTTPException(403,'Team access is paused. Ask the owner to restore Business.')
        if not project:
            return
        try:
            project = UUID(str(project))
        except ValueError:
            raise HTTPException(404,'Project not found.') from None
        if not c.execute('SELECT 1 FROM purchasing_projects WHERE id=%s AND workspace_id=%s',
                         (project,workspace)).fetchone():
            raise HTTPException(404,'Project not found.')
        if internal:
            return
        path = request.scope['route'].path
        for segment,feature in [('/weights/ahp','ahp'),('/weights/ai','ai'),
                                ('/sensitivity/scenarios','scenarios'),('/sensitivity','sensitivity'),
                                ('/report.pdf','pdf'),('/rankings/recommendation','ai')]:
            if segment in path:
                if feature not in sub['features']:
                    raise HTTPException(402,'This tool requires Professional or Business. Upgrade your plan to continue.')
                break


def check_capacity(c, resource_id, project_id=None):
    workspace = database.workspace.get()
    if not workspace or workspace==service.INTERNAL:
        return
    sub = service.subscription(c,workspace,True)
    if project_id:
        counts = c.execute("""SELECT count(*) AS used,bool_or(id=%s) AS retry FROM project_suppliers
                              WHERE project_id=%s""",(resource_id,project_id)).fetchone()
        limit, label = sub['suppliers'], 'suppliers per project'
    else:
        counts = c.execute("""SELECT count(*) AS used,bool_or(id=%s) AS retry FROM purchasing_projects
                              WHERE workspace_id=%s""",(resource_id,workspace)).fetchone()
        limit, label = sub['projects'], 'active projects'
    if limit and counts['used']>=limit and not counts['retry']:
        raise HTTPException(402,f"{sub['name']} allows {limit} {label}. Existing records are preserved. Review your plan.")


class Input(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Registration(Input):
    username: str = Field(min_length=3,max_length=80)
    display_name: str = Field(min_length=1,max_length=100)
    password: str = Field(min_length=15,max_length=128,repr=False)

    @field_validator('username')
    @classmethod
    def normalize(cls,value):
        return auth.username(value)

    @field_validator('display_name')
    @classmethod
    def trim(cls,value):
        if not value.strip():
            raise ValueError('Enter your display name.')
        return value.strip()


class Member(Registration):
    role: Literal['officer','approver']


class Permissions(Input):
    role: Literal['officer','approver']
    manage_team: StrictBool
    expected_updated_at: datetime


class Checkout(Input):
    request_id: UUID
    plan: str = Field(max_length=32)
    kind: Literal['renew','change'] = 'change'


class Inquiry(Input):
    model_config = ConfigDict(str_strip_whitespace=True,extra='forbid')
    contact: str = Field(min_length=3,max_length=150)
    message: str = Field(min_length=5,max_length=1500)


def insert_user(c, workspace, data, owner):
    row = c.execute("""INSERT INTO auth_users(id,workspace_id,username,display_name,password_hash,role,must_change)
                       VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(username) DO NOTHING RETURNING *""",
                    (uuid4(),workspace,data.username,data.display_name,auth.HASHER.hash(data.password),
                     'officer' if owner else data.role,not owner)).fetchone()
    if not row:
        raise HTTPException(409,'Choose another username.')
    return row


def create_customer(c, data):
    workspace = c.execute('INSERT INTO workspaces DEFAULT VALUES RETURNING id').fetchone()['id']
    row = insert_user(c,workspace,data,True)
    c.execute('UPDATE workspaces SET owner_id=%s WHERE id=%s',(row['id'],workspace))
    c.execute('INSERT INTO subscriptions(workspace_id) VALUES (%s)',(workspace,))
    service.record(c,workspace,row['id'],'registered','free')
    return row


@router.post('/api/auth/register',status_code=201)
def register(data: Registration, request: Request, response: Response):
    if not registration_enabled():
        raise HTTPException(403,"Public workspace registration is disabled.")
    if auth.resolve_session(request.cookies.get(auth.cookie_name())):
        raise HTTPException(409,'Sign out before creating a workspace.')
    with database.connect() as c:
        key = auth.token_hash('register:'+request.client.host)
        limit = c.execute("""INSERT INTO auth_login_limits(key,failures,window_started) VALUES (%s,1,now())
            ON CONFLICT(key) DO UPDATE SET
            failures=CASE WHEN auth_login_limits.window_started<now()-interval '10 minutes' THEN 1 ELSE auth_login_limits.failures+1 END,
            window_started=CASE WHEN auth_login_limits.window_started<now()-interval '10 minutes' THEN now() ELSE auth_login_limits.window_started END
            RETURNING failures""",(key,)).fetchone()
    if limit['failures']>15:
        raise HTTPException(429,'Too many registration attempts. Try again in ten minutes.')
    with database.connect() as c:
        row = create_customer(c,data)
        raw = auth.issue_session(c,row['id'])
        user = auth.session_user(c,row)
    auth.set_cookie(response,raw)
    return dict(user=user,csrf_token=auth.csrf_token(raw),setup_required=False)


@router.get('/api/billing')
def overview():
    workspace = database.workspace.get()
    user = auth.actor()
    with database.connect() as c:
        result = dict(plans=c.execute("SELECT * FROM subscription_plans ORDER BY amount").fetchall(),
                      demo=demo_enabled(), owner=user['owner'], subscription=None, transactions=[], members=[],
                      can_manage_team=False, ai_mode=ai_mode())
        if workspace==service.INTERNAL:
            return result
        sub = service.subscription(c,workspace)
        result['subscription'] = sub
        result['can_manage_team'] = bool(team_access(c,workspace,sub))
        result['usage'] = c.execute("""SELECT count(*) AS projects,coalesce(max(n),0) AS largest
            FROM (SELECT p.id,count(s.id) n FROM purchasing_projects p
            LEFT JOIN project_suppliers s ON p.id=s.project_id GROUP BY p.id) t""").fetchone()
        if user['owner']:
            result['transactions'] = c.execute("""SELECT t.*,i.number FROM payment_transactions t
                LEFT JOIN invoices i ON i.transaction_id=t.id WHERE workspace_id=%s ORDER BY t.created_at DESC""",
                (workspace,)).fetchall()
        else:
            sub.pop('payment_reference')
        if result['can_manage_team']:
            result['members'] = c.execute("""SELECT id,display_name,role FROM auth_users
                WHERE workspace_id=%s AND active AND id<>%s ORDER BY created_at""",(workspace,user['id'])).fetchall()
        return result


def team_access(c, workspace, sub):
    if 'team' not in sub['features']:
        return None
    return c.execute("""SELECT w.owner_id, w.owner_id=u.id AS owner
        FROM auth_users u JOIN workspaces w ON w.id=u.workspace_id
        WHERE u.workspace_id=%s AND u.id=%s AND u.active AND NOT u.must_change
        AND (w.owner_id=u.id OR u.manage_team)""",(workspace,auth.actor_id())).fetchone()


def require_team(c, workspace):
    require_demo()
    # Serialize grants, revocations and seat counts with subscription changes.
    # Recheck the actor after waiting for the lock, even for an existing session.
    sub = service.subscription(c,workspace,True)
    if 'team' not in sub['features']:
        raise HTTPException(402,'Team Management requires a Business subscription.')
    access = team_access(c,workspace,sub)
    if not access:
        raise HTTPException(403,'Only the workspace owner or a team manager can manage members.')
    return sub, access


def editable(access, row):
    return row['id'] != access['owner_id'] and (access['owner'] or not row['manage_team'])


def member_to_change(c, workspace, user_id, access):
    row = c.execute("""SELECT id,role,manage_team,updated_at FROM auth_users
        WHERE workspace_id=%s AND id=%s AND active FOR UPDATE""",(workspace,user_id)).fetchone()
    if not row:
        raise HTTPException(404,'Member not found.')
    if not editable(access,row):
        raise HTTPException(403,'You cannot change this member’s access.')
    return row


@router.get('/api/billing/members')
def list_members():
    workspace = database.workspace.get()
    with database.connect() as c:
        sub, access = require_team(c,workspace)
        rows = c.execute("""SELECT id,username,display_name,role,manage_team,updated_at,
            CASE WHEN must_change THEN 'Invited' ELSE 'Active' END AS status
            FROM auth_users WHERE workspace_id=%s AND active
            ORDER BY (id=%s) DESC,created_at,id""",(workspace,access['owner_id'])).fetchall()
        for row in rows:
            row.update(owner=row['id']==access['owner_id'],editable=editable(access,row))
        return dict(owner=access['owner'],limit=sub['members'],members=rows)


@router.post('/api/billing/members',status_code=201)
def add_member(data: Member):
    workspace = database.workspace.get()
    with database.connect() as c:
        sub, _ = require_team(c,workspace)
        count = c.execute('SELECT count(*) AS n FROM auth_users WHERE workspace_id=%s AND active',
                          (workspace,)).fetchone()['n']
        if count>=sub['members']:
            raise HTTPException(402,'All seats are assigned. Remove a member before inviting another.')
        row = insert_user(c,workspace,data,False)
        service.record(c,workspace,auth.actor_id(),'member added',sub['plan'])
        return auth.public_user(row)


@router.patch('/api/billing/members/{user_id}',status_code=204)
def edit_member(user_id: UUID, data: Permissions):
    workspace = database.workspace.get()
    with database.connect() as c:
        sub, access = require_team(c,workspace)
        row = member_to_change(c,workspace,user_id,access)
        if data.manage_team and not access['owner']:
            raise HTTPException(403,'Only the workspace owner can appoint managers.')
        if data.expected_updated_at != row['updated_at']:
            raise HTTPException(409,'This member changed. Refresh the list before editing.')
        if (row['role'],row['manage_team']) == (data.role,data.manage_team):
            return
        c.execute("""UPDATE auth_users SET role=%s,manage_team=%s,updated_at=clock_timestamp()
            WHERE workspace_id=%s AND id=%s""",(data.role,data.manage_team,workspace,user_id))
        c.execute('DELETE FROM auth_sessions WHERE user_id=%s',(user_id,))
        service.record(c,workspace,auth.actor_id(),'member permissions updated',sub['plan'])


@router.delete('/api/billing/members/{user_id}',status_code=204)
def remove_member(user_id: UUID):
    workspace = database.workspace.get()
    with database.connect() as c:
        sub, access = require_team(c,workspace)
        member_to_change(c,workspace,user_id,access)
        c.execute("""UPDATE auth_users SET active=false,manage_team=false,updated_at=clock_timestamp()
            WHERE workspace_id=%s AND id=%s""",(workspace,user_id))
        c.execute('DELETE FROM auth_sessions WHERE user_id=%s',(user_id,))
        service.record(c,workspace,auth.actor_id(),'member removed',sub['plan'])


@router.post('/api/billing/checkout')
def checkout(data: Checkout):
    workspace = require_owner()
    with database.connect() as c:
        return service.checkout(c,workspace,data.request_id,data.plan,data.kind)


@router.post('/api/billing/checkout/{payment}/{action}')
def simulate(payment: UUID, action: Literal['confirm','decline','cancel']):
    workspace = require_owner()
    with database.connect() as c:
        return service.settle(c,workspace,auth.actor_id(),payment,service.DemoProvider().outcome(action))


@router.post('/api/billing/subscription/{action}')
def change(action: Literal['cancel','expire','downgrade']):
    workspace = require_owner()
    with database.connect() as c:
        service.lifecycle(c,workspace,auth.actor_id(),action)
    return {'ok':True}


@router.post('/api/billing/inquiries',status_code=201)
def inquiry(data: Inquiry):
    workspace = require_owner()
    with database.connect() as c:
        return c.execute("""INSERT INTO enterprise_inquiries(workspace_id,contact,message)
                            VALUES (%s,%s,%s) RETURNING id""",(workspace,data.contact,data.message)).fetchone()


@router.get('/api/billing/invoices/{number}')
def invoice(number: int):
    workspace = require_owner()
    with database.connect() as c:
        row = c.execute("""SELECT i.*,t.amount,t.currency FROM invoices i JOIN payment_transactions t
            ON i.transaction_id=t.id WHERE t.workspace_id=%s AND i.number=%s AND t.status='successful'""",
            (workspace,number)).fetchone()
    if not row:
        raise HTTPException(404,'Invoice not found.')
    dollars,cents = divmod(row['amount'],100)
    content = (f"SUPPLIER-SMART DSS | DEMO-{number}\nSIMULATION ONLY. No money collected.\n"
               f"Issued {row['issued_at'].isoformat()}\nTransaction {row['transaction_id']}\n"
               f"{row['plan_name']} / 1 month\nTotal USD {dollars}.{cents:02d}\n")
    return Response(content,media_type='text/plain',headers={'Content-Disposition':f'attachment; filename="DEMO-{number}.txt"'})


@router.get('/api/billing/revenue')
def revenue():
    if auth.actor()['role']!='administrator':
        raise HTTPException(403,'Administrator access required.')
    with database.connect() as c:
        for due in c.execute("SELECT workspace_id FROM subscriptions WHERE period_end<=now() ORDER BY workspace_id").fetchall():
            service.subscription(c,due['workspace_id'],True)
        counts = c.execute("""SELECT count(*) AS customers,count(*) FILTER(WHERE s.plan='free') AS free,
            count(*) FILTER(WHERE p.amount>0) AS paying,count(*) FILTER(WHERE s.status='active') AS active,
            count(*) FILTER(WHERE s.status='cancelled') AS cancelled,count(*) FILTER(WHERE s.status='expired') AS expired,
            coalesce(sum(p.amount) FILTER(WHERE s.status='active'),0) AS mrr,
            count(*) FILTER(WHERE EXISTS(SELECT FROM payment_transactions t WHERE t.workspace_id=s.workspace_id
                AND t.status='successful')) AS converted FROM subscriptions s JOIN subscription_plans p ON s.plan=p.code""").fetchone()
        counts['arr'] = counts['mrr']*12
        counts['conversion'] = round(counts['converted']*100/max(1,counts['customers']),1)
        counts.update(c.execute("""SELECT count(*) AS successful,coalesce(sum(amount),0) AS total
                                  FROM payment_transactions WHERE status='successful'""").fetchone())
        counts['monthly'] = c.execute("""SELECT to_char(completed_at AT TIME ZONE 'UTC','YYYY-MM') AS month,
            sum(amount) AS amount,count(*) AS payments FROM payment_transactions WHERE status='successful'
            GROUP BY 1 ORDER BY 1 DESC""").fetchall()
        counts['distribution'] = c.execute("""SELECT p.name,count(s.id) AS customers FROM subscription_plans p
            LEFT JOIN subscriptions s ON s.plan=p.code GROUP BY p.name,p.amount ORDER BY p.amount""").fetchall()
        counts['recent'] = c.execute("""SELECT id,plan,amount,status,created_at,completed_at FROM payment_transactions
                                     ORDER BY created_at DESC LIMIT 50""").fetchall()
        counts['inquiries'] = c.execute("""SELECT contact,message,created_at FROM enterprise_inquiries
                                         ORDER BY created_at DESC LIMIT 50""").fetchall()
        return {**counts,'provider':'demo','real_revenue':0}
