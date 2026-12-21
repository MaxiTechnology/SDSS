"""Workspace entitlements and serialized subscription transitions. All amounts are USD cents."""
from uuid import UUID
from fastapi import HTTPException

INTERNAL = str(UUID(int=0))


def record(c, workspace, actor, action, plan, payment=None):
    c.execute("""INSERT INTO subscription_history(workspace_id,actor_id,action,plan,transaction_id)
                 VALUES (%s,%s,%s,%s,%s)""", (workspace,actor,action,plan,payment))


def finish(c, payment, outcome):
    c.execute("""UPDATE payment_transactions SET status=%s,completed_at=clock_timestamp()
                 WHERE id=%s AND status='pending'""", (outcome,payment))
    c.execute("INSERT INTO payment_events(transaction_id,outcome) VALUES (%s,%s)", (payment,outcome))


def close_pending(c, workspace):
    pending = c.execute("SELECT id FROM payment_transactions WHERE workspace_id=%s AND status='pending'",
                        (workspace,)).fetchone()
    if pending:
        finish(c,pending['id'],'cancelled')


def change_to_free(c, workspace, action, actor=None):
    close_pending(c, workspace)
    expired = action == 'expired'
    c.execute("""UPDATE subscriptions SET plan='free',status=%s,period_start=now(),period_end=NULL,
                 expires_at=CASE WHEN %s THEN now() END,renew_at=NULL,payment_reference=NULL,
                 cancelled_at=CASE WHEN %s THEN cancelled_at END,revision=revision+1,updated_at=now()
                 WHERE workspace_id=%s""", ('expired' if expired else 'active',expired,expired,workspace))
    record(c,workspace,actor,action,'free')


def subscription(c, workspace, lock=False):
    query = """SELECT s.*,p.name,p.amount,p.projects,p.suppliers,p.members,p.features,
                      s.period_end<=clock_timestamp() AS due
               FROM subscriptions s JOIN subscription_plans p ON s.plan=p.code
               WHERE s.workspace_id=%s"""
    if lock:
        # A concurrent upgrade may change the plan while waiting. Join the new plan
        # in a fresh READ COMMITTED snapshot after acquiring the workspace lock.
        c.execute('SELECT id FROM subscriptions WHERE workspace_id=%s FOR UPDATE',(workspace,))
    row = c.execute(query, (workspace,)).fetchone()
    if not row:
        raise HTTPException(403,'Customer workspace required.')
    if row['due']:
        if not lock:
            return subscription(c,workspace,True)
        change_to_free(c,workspace,'expired')
        return subscription(c,workspace)
    return row


def checkout(c, workspace, request_id, plan, kind):
    sub = subscription(c,workspace,True)
    prior = c.execute("SELECT * FROM payment_transactions WHERE workspace_id=%s AND request_id=%s",
                      (workspace,request_id)).fetchone()
    if prior:
        if prior['plan'] != plan or prior['kind'] != kind:
            raise HTTPException(409,'This request was already used for a different checkout.')
        return prior
    price = c.execute("""SELECT amount FROM subscription_plans WHERE code=%s AND self_service
                         AND interval_unit='month' AND amount>0""", (plan,)).fetchone()
    if not price or (kind=='renew') != (plan==sub['plan']) or (kind=='renew' and not sub['renew_at']):
        raise HTTPException(409,'This plan change or renewal is unavailable. Refresh your subscription.')
    pending = c.execute("SELECT * FROM payment_transactions WHERE workspace_id=%s AND status='pending'",
                        (workspace,)).fetchone()
    if pending:
        if pending['plan']==plan and pending['kind']==kind:
            return pending
        raise HTTPException(409,'Finish or cancel the pending checkout in Billing History first.')
    return c.execute("""INSERT INTO payment_transactions(workspace_id,request_id,revision,plan,kind,amount)
                        VALUES (%s,%s,%s,%s,%s,%s) RETURNING *""",
                     (workspace,request_id,sub['revision'],plan,kind,price['amount'])).fetchone()


class DemoProvider:
    # Only the local simulator understands these test actions. No client status field.
    def outcome(self, action):
        return {'confirm':'successful','decline':'failed','cancel':'cancelled'}[action]


def settle(c, workspace, actor, payment, outcome):
    """Call only after provider verification. Lock subscription before payment, including retries."""
    sub = subscription(c,workspace,True)
    tx = c.execute("""SELECT * FROM payment_transactions WHERE workspace_id=%s AND id=%s FOR UPDATE""",
                   (workspace,payment)).fetchone()
    if not tx:
        raise HTTPException(404,'Checkout not found.')
    if tx['status'] != 'pending':
        return tx
    price = c.execute("SELECT name,amount FROM subscription_plans WHERE code=%s AND self_service FOR SHARE",
                      (tx['plan'],)).fetchone()
    if not price or price['amount']!=tx['amount'] or sub['revision']!=tx['revision']:
        outcome = 'cancelled'
    finish(c,payment,outcome)
    if outcome=='successful':
        start = sub['period_end'] if tx['kind']=='renew' else None
        c.execute("""UPDATE subscriptions SET plan=%s,status='active',cancelled_at=NULL,expires_at=NULL,
                     period_start=coalesce(%s,now()),period_end=coalesce(%s,now())+interval '1 month',
                     renew_at=coalesce(%s,now())+interval '1 month',payment_reference=%s,
                     updated_at=now(),revision=revision+1 WHERE workspace_id=%s""",
                  (tx['plan'],start,start,start,payment,workspace))
        c.execute("INSERT INTO invoices(transaction_id,plan_name) VALUES (%s,%s)", (payment,price['name']))
        record(c,workspace,actor,tx['kind'],tx['plan'],payment)
    return {**tx,'status':outcome}


def lifecycle(c, workspace, actor, action):
    sub = subscription(c,workspace,True)
    if sub['plan']=='free':
        raise HTTPException(409,'This workspace already has Free access.')
    if action=='cancel':
        if sub['cancelled_at']:
            return
        close_pending(c,workspace)
        c.execute("""UPDATE subscriptions SET status='cancelled',cancelled_at=now(),expires_at=period_end,
                     renew_at=NULL,updated_at=now(),revision=revision+1 WHERE workspace_id=%s""",(workspace,))
        record(c,workspace,actor,'cancelled',sub['plan'])
    else:
        change_to_free(c,workspace,'expired' if action=='expire' else 'downgrade',actor)
