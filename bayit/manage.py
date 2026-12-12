"""Run PostgreSQL migrations and import a legacy Bayit backup from a workstation."""

import argparse
import hashlib
import json
import os
import sqlite3
from contextlib import closing
from getpass import getpass
from pathlib import Path
from uuid import UUID

import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

from .postgres import LOCK_SQL, RUNTIME_ROLE, connect


MIGRATIONS = Path(__file__).resolve().parents[1] / "migrations"
LEGACY_FIELDS = {
    "roommates": ("id", "name", "color", "created_at"),
    "stays": ("id", "roommate_id", "start", "finish"),
    "bills": ("id", "type", "amount_cents", "start", "finish", "note", "created_at"),
    "allocations": ("id", "bill_id", "roommate_id", "name", "color", "days", "amount_cents", "paid_at"),
    "meta": ("key", "value"),
}


def migrate(dsn, certificate=None, *, directory=MIGRATIONS):
    """Apply append-only migrations once, transactionally, in filename order."""
    paths = sorted(directory.glob("*.sql"))
    if not paths:
        raise ValueError("No migration files found.")
    applied = []
    with connect(dsn, certificate) as database:
        database.execute("SELECT pg_advisory_xact_lock(38125516301761904)")
        database.execute("CREATE SCHEMA IF NOT EXISTS bayit")
        database.execute("""
            CREATE TABLE IF NOT EXISTS bayit.schema_migrations (
                version text PRIMARY KEY,
                sha256 text NOT NULL,
                applied_at timestamptz NOT NULL DEFAULT now()
            )
        """)
        database.execute("REVOKE ALL ON TABLE bayit.schema_migrations FROM PUBLIC, anon, authenticated, service_role")
        installed = {row["version"]: row["sha256"] for row in database.execute(
            "SELECT version, sha256 FROM bayit.schema_migrations"
        )}
        if not installed.keys() <= {path.name for path in paths}:
            raise ValueError("This checkout is missing a migration already applied to PostgreSQL.")

        for path in paths:
            # Normalize CRLF so Windows and Linux checkouts have the same checksum.
            source = path.read_text(encoding="utf-8")
            digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
            if path.name in installed:
                if installed[path.name] != digest:
                    raise ValueError(f"Applied migration changed: {path.name}. Add a new migration instead.")
                continue
            if installed and path.name < max(installed):
                raise ValueError(f"Migration is out of order: {path.name}.")
            database.execute(source)
            database.execute("INSERT INTO bayit.schema_migrations(version, sha256) VALUES (%s, %s)",
                             (path.name, digest))
            applied.append(path.name)
    return applied


def set_runtime_password(dsn, certificate, password):
    if len(password) < 24:
        raise ValueError("Use a generated runtime password of at least 24 characters.")
    with connect(dsn, certificate) as database:
        verifier = database.pgconn.encrypt_password(password.encode("utf-8"), RUNTIME_ROLE.encode("ascii"),
                                                   algorithm=b"scram-sha-256").decode("ascii")
        database.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(
            sql.Identifier(RUNTIME_ROLE), sql.Literal(verifier)
        ))


def read_legacy(path):
    path = Path(path).resolve(strict=True)
    if not path.is_file():
        raise ValueError("Select a Bayit SQLite backup file.")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as source, \
            closing(sqlite3.connect(":memory:")) as snapshot:
        source.backup(snapshot)
        snapshot.row_factory = sqlite3.Row
        if snapshot.execute("PRAGMA quick_check").fetchone()[0] != "ok" or snapshot.execute(
            "PRAGMA foreign_key_check"
        ).fetchone():
            raise ValueError("The SQLite backup did not pass integrity checks.")
        try:
            rows = {table: [dict(row) for row in snapshot.execute(
                f"SELECT {', '.join(fields)} FROM {table} ORDER BY {fields[0]}"
            )] for table, fields in LEGACY_FIELDS.items()}
        except sqlite3.OperationalError:
            raise ValueError("This file does not have the legacy Bayit SQLite schema.") from None
    encoded = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return rows, hashlib.sha256(encoded).hexdigest()


def insert_legacy(database, owner, rows):
    roommates = {}
    bills = {}
    for row in rows["roommates"]:
        new = database.execute("""
            INSERT INTO bayit.roommates(owner_id, name, color, created_at)
            VALUES (%s, %s, %s, %s) RETURNING id
        """, (owner, row["name"], row["color"], row["created_at"])).fetchone()
        roommates[row["id"]] = new["id"]
    for row in rows["stays"]:
        database.execute("INSERT INTO bayit.stays(owner_id, roommate_id, start, finish) VALUES (%s, %s, %s, %s)",
                         (owner, roommates[row["roommate_id"]], row["start"], row["finish"]))
    for row in rows["bills"]:
        new = database.execute("""
            INSERT INTO bayit.bills(owner_id, type, amount_cents, start, finish, note, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id
        """, (owner, row["type"], row["amount_cents"], row["start"], row["finish"], row["note"],
              row["created_at"])).fetchone()
        bills[row["id"]] = new["id"]
    for row in rows["allocations"]:
        roommate = roommates[row["roommate_id"]] if row["roommate_id"] is not None else None
        database.execute("""
            INSERT INTO bayit.allocations(owner_id, bill_id, roommate_id, name, color, days, amount_cents, paid_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (owner, bills[row["bill_id"]], roommate, row["name"], row["color"], row["days"],
              row["amount_cents"], row["paid_at"]))
    for row in rows["meta"]:
        database.execute("INSERT INTO bayit.meta(owner_id, key, value) VALUES (%s, %s, %s)",
                         (owner, row["key"], row["value"]))


def import_legacy(dsn, certificate, path, email, *, apply=False, owner_id=None, include_demo=False):
    """Inspect by default. An explicit import assigns the full snapshot to one account."""
    rows, digest = read_legacy(path)
    counts = {table: len(values) for table, values in rows.items()}
    if not counts["roommates"] and not counts["bills"]:
        raise ValueError("This legacy database has no household data to import.")
    if not include_demo and any(row["key"] == "demo" for row in rows["meta"]):
        raise ValueError("This file contains demo data. Use a real backup, or pass --include-demo on purpose.")

    with connect(dsn, certificate) as database:
        database.execute("SET LOCAL TIME ZONE 'UTC'")
        users = database.execute("""
            SELECT id, email FROM auth.users
            WHERE lower(email) = lower(%s) AND email_confirmed_at IS NOT NULL
        """, (email.strip(),)).fetchall()
        if len(users) != 1:
            raise ValueError("Expected one confirmed Supabase account with that email address.")
        user = users[0]
        owner = user["id"]
        if apply and owner_id != owner:
            raise ValueError("Run the preview first, then pass its exact user UUID with --owner-id.")
        # Serialize with online edits to the same account, and with other imports.
        database.execute("SELECT pg_advisory_xact_lock(38125516301761905)")
        database.execute(LOCK_SQL, (str(owner),))
        prior = database.execute("SELECT owner_id FROM bayit.legacy_imports WHERE source_digest = %s",
                                 (digest,)).fetchone()
        if prior and prior["owner_id"] != owner:
            raise ValueError("This backup was already imported into a different account.")
        result = {"owner_id": str(owner), "email": user["email"], "row_counts": counts}
        if prior:
            return {**result, "status": "already_imported"}
        for table in LEGACY_FIELDS:
            query = sql.SQL("SELECT 1 FROM bayit.{} WHERE owner_id = %s LIMIT 1").format(sql.Identifier(table))
            if database.execute(query, (owner,)).fetchone():
                raise ValueError("The target account already has data. Import only into an empty account.")
        if not apply:
            return {**result, "status": "preview"}

        insert_legacy(database, owner, rows)
        for table, expected in counts.items():
            query = sql.SQL("SELECT count(*) AS total FROM bayit.{} WHERE owner_id = %s").format(sql.Identifier(table))
            if database.execute(query, (owner,)).fetchone()["total"] != expected:
                raise ValueError("Imported row counts did not match. All changes were rolled back.")
        database.execute("INSERT INTO bayit.legacy_imports(source_digest, owner_id, row_counts) VALUES (%s, %s, %s)",
                         (digest, owner, Jsonb(counts)))
        return {**result, "status": "imported"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="Apply new schema migrations")
    commands.add_parser("set-runtime-password", help="Set the restricted database role password from a hidden prompt")
    importer = commands.add_parser("import-legacy", help="Preview or import a legacy SQLite backup")
    importer.add_argument("backup", type=Path)
    importer.add_argument("--owner-email", required=True)
    importer.add_argument("--owner-id", type=UUID)
    importer.add_argument("--apply", action="store_true")
    importer.add_argument("--include-demo", action="store_true")
    args = parser.parse_args()
    certificate = os.environ.get("BAYIT_DB_CA_FILE")
    if not certificate or not Path(certificate).is_file():
        parser.exit(1, "Set BAYIT_DB_CA_FILE to the downloaded Supabase database CA certificate.\n")
    dsn = os.environ.get("BAYIT_ADMIN_DATABASE_URL") or getpass("Supabase admin database URL: ")
    try:
        if args.command == "migrate":
            print("Applied: " + (", ".join(migrate(dsn, certificate)) or "already up to date"))
        elif args.command == "set-runtime-password":
            password = getpass("New password for bayit_runtime: ")
            if password != getpass("Repeat bayit_runtime password: "):
                raise ValueError("The passwords do not match.")
            set_runtime_password(dsn, certificate, password)
            print("Runtime password updated.")
        else:
            result = import_legacy(dsn, certificate, args.backup, args.owner_email,
                                   apply=args.apply, owner_id=args.owner_id, include_demo=args.include_demo)
            print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    except (psycopg.Error, sqlite3.Error, KeyError) as error:
        # Driver error text may include private values from the source or connection.
        parser.exit(1, f"Database operation failed ({type(error).__name__}). No transaction was committed.\n")


if __name__ == "__main__":
    main()
