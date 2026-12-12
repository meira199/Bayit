CREATE TABLE bayit.legacy_imports (
    source_digest text PRIMARY KEY,
    owner_id uuid NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    row_counts jsonb NOT NULL,
    imported_at timestamptz NOT NULL DEFAULT now()
);

REVOKE ALL ON TABLE bayit.legacy_imports FROM PUBLIC, anon, authenticated, service_role, bayit_runtime;
ALTER TABLE bayit.legacy_imports ENABLE ROW LEVEL SECURITY;
ALTER TABLE bayit.legacy_imports FORCE ROW LEVEL SECURITY;
