"""Account-scoped PostgreSQL connections. The database role cannot bypass RLS."""

from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row


RUNTIME_ROLE = "bayit_runtime"
LOCK_SQL = "SELECT pg_advisory_xact_lock(hashtextextended(%s, 42))"


def connect(dsn, certificate=None):
    options = {"sslmode": "verify-full", "sslrootcert": certificate} if certificate else {}
    return psycopg.connect(dsn, connect_timeout=7, row_factory=dict_row,
                           prepare_threshold=None, **options)


def verify_runtime_role(connection):
    role = connection.execute("""
        SELECT current_user AS name, rolsuper OR rolbypassrls OR rolcreaterole AS privileged
        FROM pg_roles WHERE rolname = current_user
    """).fetchone()
    if role["name"] != RUNTIME_ROLE or role["privileged"]:
        raise RuntimeError("Use the restricted bayit_runtime role for the application connection.")


def verify_schema(dsn, certificate):
    with connect(dsn, certificate) as connection:
        verify_runtime_role(connection)
        tables = connection.execute("""
            SELECT c.relname, c.relrowsecurity AND c.relforcerowsecurity AS protected
            FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'bayit' AND c.relname IN ('roommates','stays','bills','allocations','meta')
        """).fetchall()
        if len(tables) != 5 or not all(row["protected"] for row in tables):
            raise RuntimeError("Run the Bayit database migrations before deploying the application.")
        connection.execute("SELECT id FROM bayit.bills LIMIT 0")


@contextmanager
def account_connection(dsn, certificate, user_id, *, writable):
    with connect(dsn, certificate) as connection:
        if not writable:
            connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        connection.execute("SET LOCAL search_path TO pg_catalog, bayit, pg_temp")
        connection.execute("SET LOCAL TIME ZONE 'UTC'")
        connection.execute("SET LOCAL statement_timeout TO '15s'")
        connection.execute("SET LOCAL lock_timeout TO '8s'")
        connection.execute("SELECT set_config('bayit.user_id', %s, true)", (str(user_id),))
        if writable:
            connection.execute(LOCK_SQL, (str(user_id),))
        yield AccountDB(connection)


class AccountDB:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, query, parameters=()):
        # Queries are static, and the same statements are used in local SQLite mode.
        return self.connection.execute(query.replace("?", "%s"), parameters)

    def __enter__(self):
        self.savepoint = self.connection.transaction()
        self.savepoint.__enter__()
        return self

    def __exit__(self, *exception):
        return self.savepoint.__exit__(*exception)
