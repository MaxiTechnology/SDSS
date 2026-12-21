-- Team administration is delegated separately from procurement and approval.
ALTER TABLE auth_users ADD COLUMN manage_team boolean NOT NULL DEFAULT false,
    ADD CONSTRAINT customer_team_manager CHECK (
        NOT manage_team OR (active AND role IN ('officer','approver')
            AND workspace_id <> '00000000-0000-0000-0000-000000000000')
    );
INSERT INTO sdss_migrations(version) VALUES (18);
