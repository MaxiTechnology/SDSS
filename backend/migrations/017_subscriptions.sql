-- The original shared installation has its own permanent, unmetered workspace.
CREATE TABLE workspaces (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_id uuid UNIQUE REFERENCES auth_users(id),
    created_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO workspaces(id) VALUES ('00000000-0000-0000-0000-000000000000');
CREATE FUNCTION current_workspace() RETURNS uuid LANGUAGE sql STABLE AS $$
    SELECT coalesce(nullif(current_setting('sdss.workspace',true),'')::uuid,
                    '00000000-0000-0000-0000-000000000000'::uuid)
$$;
ALTER TABLE auth_users ADD COLUMN workspace_id uuid NOT NULL
    DEFAULT '00000000-0000-0000-0000-000000000000' REFERENCES workspaces(id);
CREATE INDEX auth_members ON auth_users(workspace_id);
ALTER TABLE auth_users ADD CONSTRAINT internal_admin CHECK
    (role <> 'administrator' OR workspace_id='00000000-0000-0000-0000-000000000000');
ALTER TABLE auth_users ADD UNIQUE(workspace_id,id);
ALTER TABLE workspaces ADD FOREIGN KEY (id,owner_id) REFERENCES auth_users(workspace_id,id);
ALTER TABLE purchasing_projects ADD COLUMN workspace_id uuid NOT NULL DEFAULT current_workspace() REFERENCES workspaces(id);
CREATE INDEX workspace_projects ON purchasing_projects(workspace_id);
ALTER TABLE purchasing_projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE purchasing_projects FORCE ROW LEVEL SECURITY;
CREATE POLICY own_projects ON purchasing_projects USING (workspace_id=current_workspace());
ALTER TABLE criteria_templates ENABLE ROW LEVEL SECURITY;
ALTER TABLE criteria_templates FORCE ROW LEVEL SECURITY;
CREATE POLICY own_templates ON criteria_templates USING
    (EXISTS (SELECT FROM purchasing_projects WHERE id=source_project_id));
ALTER TABLE template_applications ENABLE ROW LEVEL SECURITY;
ALTER TABLE template_applications FORCE ROW LEVEL SECURITY;
CREATE POLICY own_applications ON template_applications USING
    (EXISTS (SELECT FROM purchasing_projects WHERE id=project_id));

CREATE TABLE subscription_plans (
    code text PRIMARY KEY, name text NOT NULL, amount integer NOT NULL CHECK(amount>=0),
    interval_unit text NOT NULL CHECK(interval_unit IN ('month','year')),
    projects integer CHECK(projects>0), suppliers integer CHECK(suppliers>0),
    members integer CHECK(members>0), features text[] NOT NULL,
    fair_use boolean NOT NULL DEFAULT false, self_service boolean NOT NULL DEFAULT false
);
INSERT INTO subscription_plans VALUES
 ('free','Free',0,'month',2,5,1,'{manual,topsis,results}',false,false),
 ('professional','Professional',1500,'month',20,50,1,'{manual,topsis,results,ahp,ai,sensitivity,scenarios,pdf}',false,true),
 ('business','Business',4900,'month',1000,500,10,'{manual,topsis,results,ahp,ai,sensitivity,scenarios,pdf,team,history,priority}',true,true),
 ('enterprise','Enterprise',150000,'year',NULL,NULL,NULL,'{}',false,false);
CREATE TABLE subscriptions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id uuid UNIQUE NOT NULL REFERENCES workspaces(id),
    plan text NOT NULL DEFAULT 'free' REFERENCES subscription_plans(code),
    status text NOT NULL DEFAULT 'active' CHECK(status IN ('active','cancelled','expired')),
    interval_unit text NOT NULL DEFAULT 'month' CHECK(interval_unit IN ('month','year')),
    started_at timestamptz NOT NULL DEFAULT now(), period_start timestamptz NOT NULL DEFAULT now(),
    period_end timestamptz, expires_at timestamptz, renew_at timestamptz,
    cancelled_at timestamptz, payment_reference uuid, revision integer NOT NULL DEFAULT 1,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX subscriptions_expiration ON subscriptions(period_end);
CREATE TABLE payment_transactions (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id uuid NOT NULL REFERENCES subscriptions(workspace_id),
    request_id uuid NOT NULL, revision integer NOT NULL,
    plan text NOT NULL REFERENCES subscription_plans(code),
    kind text NOT NULL CHECK(kind IN ('change','renew')),
    amount integer NOT NULL CHECK(amount>0), currency text NOT NULL DEFAULT 'USD' CHECK(currency='USD'),
    provider text NOT NULL DEFAULT 'demo' CHECK(provider='demo'),
    status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','successful','failed','cancelled')),
    created_at timestamptz NOT NULL DEFAULT now(), completed_at timestamptz,
    UNIQUE(workspace_id,request_id), UNIQUE(workspace_id,id)
);
CREATE UNIQUE INDEX one_pending ON payment_transactions(workspace_id) WHERE status='pending';
CREATE INDEX payment_timeline ON payment_transactions(completed_at);
ALTER TABLE subscriptions ADD FOREIGN KEY(workspace_id,payment_reference) REFERENCES payment_transactions(workspace_id,id);
CREATE TABLE payment_events (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), transaction_id uuid UNIQUE NOT NULL REFERENCES payment_transactions(id),
    outcome text NOT NULL CHECK(outcome IN ('successful','failed','cancelled')),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE invoices (
    number bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transaction_id uuid UNIQUE NOT NULL REFERENCES payment_transactions(id),
    plan_name text NOT NULL, issued_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE subscription_history (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    workspace_id uuid NOT NULL REFERENCES subscriptions(workspace_id),
    actor_id uuid REFERENCES auth_users(id), action text NOT NULL, plan text NOT NULL REFERENCES subscription_plans(code),
    transaction_id uuid REFERENCES payment_transactions(id), created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX subscription_activity ON subscription_history(workspace_id,created_at);
CREATE TABLE enterprise_inquiries (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(), workspace_id uuid NOT NULL REFERENCES subscriptions(workspace_id),
    contact varchar(150) NOT NULL, message varchar(1500) NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
);
INSERT INTO sdss_migrations(version) VALUES (17);
