-- Run against the same SSDSS database and schema used by the web service.
DO $migration$
BEGIN
    PERFORM pg_advisory_xact_lock(73120401);
    IF NOT EXISTS (SELECT 1 FROM sdss_migrations WHERE version = 15) THEN
        RAISE EXCEPTION 'Apply the earlier SSDSS migrations before migration 16.';
    END IF;

    IF EXISTS (SELECT 1 FROM sdss_migrations WHERE version = 16) THEN
        IF to_regclass('auth_profile_photos') IS NULL THEN
            RAISE EXCEPTION 'Migration 16 is recorded but the photo table is missing. Check the schema and backups.';
        END IF;
        RETURN;
    END IF;

    CREATE TABLE auth_profile_photos (
        user_id uuid PRIMARY KEY REFERENCES auth_users(id),
        image bytea NOT NULL CHECK (octet_length(image) BETWEEN 1 AND 2097152),
        content_type text NOT NULL CHECK (content_type IN ('image/jpeg','image/png','image/webp')),
        version uuid NOT NULL
    );
    INSERT INTO sdss_migrations(version) VALUES (16);
END;
$migration$;
