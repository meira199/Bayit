DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'bayit_runtime') THEN
        CREATE ROLE bayit_runtime LOGIN NOINHERIT NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
    END IF;
END $$;

CREATE FUNCTION bayit.request_user_id() RETURNS uuid
    LANGUAGE sql STABLE SET search_path = pg_catalog
    RETURN nullif(current_setting('bayit.user_id', true), '')::uuid;

CREATE TABLE bayit.roommates (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id uuid NOT NULL DEFAULT bayit.request_user_id() REFERENCES auth.users(id) ON DELETE CASCADE,
    name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 60),
    color text NOT NULL CHECK (color IN ('sage', 'lavender', 'peach', 'blue', 'rose', 'sand')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (owner_id, id)
);

CREATE TABLE bayit.stays (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id uuid NOT NULL DEFAULT bayit.request_user_id(),
    roommate_id bigint NOT NULL,
    start date NOT NULL,
    finish date CHECK (finish >= start),
    FOREIGN KEY (owner_id, roommate_id) REFERENCES bayit.roommates(owner_id, id) ON DELETE CASCADE
);

CREATE TABLE bayit.bills (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id uuid NOT NULL DEFAULT bayit.request_user_id() REFERENCES auth.users(id) ON DELETE CASCADE,
    type text NOT NULL CHECK (type IN ('electricity', 'water')),
    amount_cents bigint NOT NULL CHECK (amount_cents BETWEEN 1 AND 1000000000),
    start date NOT NULL,
    finish date NOT NULL CHECK (finish - start BETWEEN 0 AND 3660),
    note text NOT NULL DEFAULT '' CHECK (char_length(note) <= 500),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (owner_id, id)
);

CREATE TABLE bayit.allocations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id uuid NOT NULL DEFAULT bayit.request_user_id(),
    bill_id bigint NOT NULL,
    roommate_id bigint,
    name text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 60),
    color text NOT NULL CHECK (color IN ('sage', 'lavender', 'peach', 'blue', 'rose', 'sand')),
    days integer NOT NULL CHECK (days BETWEEN 1 AND 3661),
    amount_cents bigint NOT NULL CHECK (amount_cents BETWEEN 0 AND 1000000000),
    paid_at timestamptz,
    UNIQUE (bill_id, roommate_id),
    FOREIGN KEY (owner_id, bill_id) REFERENCES bayit.bills(owner_id, id) ON DELETE CASCADE,
    FOREIGN KEY (owner_id, roommate_id) REFERENCES bayit.roommates(owner_id, id) ON DELETE SET NULL (roommate_id)
);

CREATE TABLE bayit.meta (
    owner_id uuid NOT NULL DEFAULT bayit.request_user_id() REFERENCES auth.users(id) ON DELETE CASCADE,
    key text NOT NULL,
    value text NOT NULL,
    PRIMARY KEY (owner_id, key)
);

CREATE INDEX ON bayit.stays (owner_id, roommate_id);
CREATE INDEX ON bayit.allocations (owner_id, bill_id);
CREATE INDEX ON bayit.allocations (owner_id, roommate_id);
CREATE INDEX ON bayit.bills (owner_id, finish DESC, id DESC);

REVOKE ALL ON SCHEMA bayit FROM PUBLIC, anon, authenticated, service_role;
REVOKE ALL ON FUNCTION bayit.request_user_id() FROM PUBLIC, anon, authenticated, service_role;
GRANT USAGE ON SCHEMA bayit TO bayit_runtime;
GRANT EXECUTE ON FUNCTION bayit.request_user_id() TO bayit_runtime;
GRANT USAGE ON SEQUENCE bayit.roommates_id_seq, bayit.stays_id_seq, bayit.bills_id_seq, bayit.allocations_id_seq TO bayit_runtime;

DO $$
DECLARE
    table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY['roommates', 'stays', 'bills', 'allocations', 'meta'] LOOP
        EXECUTE format('REVOKE ALL ON TABLE bayit.%I FROM PUBLIC, anon, authenticated, service_role', table_name);
        EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE bayit.%I TO bayit_runtime', table_name);
        EXECUTE format('ALTER TABLE bayit.%I ENABLE ROW LEVEL SECURITY', table_name);
        EXECUTE format('ALTER TABLE bayit.%I FORCE ROW LEVEL SECURITY', table_name);
        EXECUTE format('CREATE POLICY account_rows ON bayit.%I TO bayit_runtime
            USING (owner_id = (SELECT bayit.request_user_id()))
            WITH CHECK (owner_id = (SELECT bayit.request_user_id()))', table_name);
    END LOOP;
END $$;
