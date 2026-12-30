-- The application sets the authenticated actor only for the current transaction.
CREATE TABLE feedback (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id uuid NOT NULL,
    workspace_id uuid NOT NULL REFERENCES workspaces(id),
    user_id uuid NOT NULL,
    category text NOT NULL CHECK (category IN
        ('Suggestion','Bug Report','Question','Feature Request','General Feedback')),
    subject varchar(120) NOT NULL CHECK (length(btrim(subject)) BETWEEN 3 AND 120),
    message varchar(4000) NOT NULL CHECK (length(btrim(message)) BETWEEN 10 AND 4000),
    rating smallint CHECK (rating BETWEEN 1 AND 5),
    status text NOT NULL DEFAULT 'New' CHECK (status IN ('New','Under Review','Resolved','Closed')),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    reviewed_by uuid REFERENCES auth_users(id),
    reviewed_at timestamptz,
    FOREIGN KEY (workspace_id,user_id) REFERENCES auth_users(workspace_id,id),
    UNIQUE(user_id,request_id),
    CHECK ((reviewed_by IS NULL) = (reviewed_at IS NULL)),
    CHECK (status = 'New' OR reviewed_by IS NOT NULL)
);
CREATE INDEX feedback_recent ON feedback(created_at DESC,id DESC);
CREATE INDEX feedback_sender ON feedback(workspace_id,user_id,created_at DESC);
CREATE INDEX feedback_queue ON feedback(status,category,created_at DESC);

ALTER TABLE feedback ENABLE ROW LEVEL SECURITY;
ALTER TABLE feedback FORCE ROW LEVEL SECURITY;
CREATE POLICY feedback_submit ON feedback FOR INSERT WITH CHECK (
    workspace_id = current_workspace()
    AND user_id = nullif(current_setting('sdss.feedback_actor',true),'')::uuid
    AND status = 'New' AND reviewed_by IS NULL
);
CREATE POLICY feedback_own ON feedback FOR SELECT USING (
    workspace_id = current_workspace()
    AND user_id = nullif(current_setting('sdss.feedback_actor',true),'')::uuid
);
CREATE FUNCTION feedback_admin() RETURNS boolean LANGUAGE sql STABLE AS $$
    SELECT EXISTS (SELECT FROM auth_users WHERE active AND role = 'administrator'
        AND workspace_id = current_workspace()
        AND id = nullif(current_setting('sdss.feedback_actor',true),'')::uuid)
$$;
CREATE POLICY feedback_read_all ON feedback FOR SELECT USING (feedback_admin());
CREATE POLICY feedback_review ON feedback FOR UPDATE USING (feedback_admin())
    WITH CHECK (feedback_admin() AND reviewed_by = nullif(current_setting('sdss.feedback_actor',true),'')::uuid);
INSERT INTO sdss_migrations(version) VALUES (19);
