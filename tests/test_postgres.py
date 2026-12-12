"""Integration tests in a disposable local PostgreSQL cluster, never a cloud database."""

import os
import re
import shutil
import socket
import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch
from uuid import UUID, uuid4

import psycopg
from psycopg.conninfo import make_conninfo

from bayit import create_app
from bayit.manage import MIGRATIONS, import_legacy, migrate, set_runtime_password
from bayit.postgres import account_connection, connect, verify_schema
from test_accounts import FakeAuth, login


PG_BIN = os.environ.get("BAYIT_TEST_PG_BIN")
ROOMMATE = {"name": "Noa", "color": "sage", "stays": [{"start": "2026-01-01", "finish": None}]}
BILL = {"type": "water", "amount": "100.01", "start": "2026-01-01", "finish": "2026-01-30"}


@unittest.skipUnless(PG_BIN, "Set BAYIT_TEST_PG_BIN to a PostgreSQL 15+ bin directory")
class PostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory(prefix="bayit-postgres-")
        cls.addClassCleanup(temporary.cleanup)
        cls.root = Path(temporary.name)
        cls.data = cls.root / "pgdata"
        cls.log = cls.root / "postgres.log"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            cls.port = sock.getsockname()[1]
        cls.admin = make_conninfo(host="127.0.0.1", port=cls.port, dbname="postgres",
                                  user="bayit_qa_admin", sslmode="disable")
        cls.runtime = make_conninfo(cls.admin, user="bayit_runtime", password="isolated-test-runtime-password")
        cls.run_pg("initdb", "-D", str(cls.data), "-U", "bayit_qa_admin", "-A", "trust", "--no-locale", "-E", "UTF8")
        cls.addClassCleanup(cls.stop_pg)
        cls.run_pg("pg_ctl", "start", "-D", str(cls.data), "-l", str(cls.log), "-w", "-t", "30",
                   "-o", f"-h 127.0.0.1 -p {cls.port}")
        # Require the generated login password for the runtime role. Admin stays local to this cluster.
        hba = cls.data / "pg_hba.conf"
        hba.write_text("host all bayit_runtime 127.0.0.1/32 scram-sha-256\n" + hba.read_text(), encoding="utf-8")
        cls.run_pg("pg_ctl", "reload", "-D", str(cls.data))
        with connect(cls.admin) as db:
            db.execute("""
                CREATE ROLE anon NOLOGIN;
                CREATE ROLE authenticated NOLOGIN;
                CREATE ROLE service_role NOLOGIN;
                CREATE SCHEMA auth;
                CREATE TABLE auth.users (id uuid PRIMARY KEY, email text UNIQUE, email_confirmed_at timestamptz);
            """)
        cls.first_migration = cls.root / "v1"
        cls.first_migration.mkdir()
        shutil.copy2(MIGRATIONS / "0001_accounts.sql", cls.first_migration)
        assert migrate(cls.admin, directory=cls.first_migration) == ["0001_accounts.sql"]
        set_runtime_password(cls.admin, None, "isolated-test-runtime-password")
        verify_schema(cls.runtime, None)

    @classmethod
    def run_pg(cls, program, *arguments, check=True):
        path = Path(PG_BIN) / (program + (".exe" if os.name == "nt" else ""))
        # A detached PostgreSQL process can keep pg_ctl's inherited pipe open on Windows.
        output = cls.root / f"{program}.log"
        with output.open("wb") as stream:
            result = subprocess.run([str(path), *arguments], cwd=cls.root, stdin=subprocess.DEVNULL,
                                    stdout=stream, stderr=subprocess.STDOUT, timeout=50, check=False,
                                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        if check and result.returncode:
            log = cls.log.read_text(encoding="utf-8", errors="replace")[-2000:] if cls.log.exists() else ""
            raise RuntimeError(f"{program} failed: {output.read_text(encoding='utf-8', errors='replace')}\n{log}")
        return result

    @classmethod
    def stop_pg(cls):
        if (cls.data / "postmaster.pid").exists():
            cls.run_pg("pg_ctl", "stop", "-D", str(cls.data), "-m", "fast", "-w", "-t", "30", check=False)

    def setUp(self):
        self.auth = FakeAuth()
        patcher = patch("bayit.auth.call_auth", self.auth)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.app = self.new_app()

    def new_app(self):
        return create_app({"TESTING": True, "ACCOUNT_MODE": True, "SECRET_KEY": "integration-key",
                           "POSTGRES_DSN": self.runtime, "POSTGRES_CA": None})

    def account(self):
        uid = uuid4()
        email = f"{uid.hex}@example.test"
        self.auth.add(email, uid=uid)
        with connect(self.admin) as db:
            db.execute("INSERT INTO auth.users VALUES (%s, %s, now())", (uid, email))
        client = self.app.test_client()
        return client, login(client, email), uid, email

    def add_roommate(self, client, headers, name="Noa"):
        response = client.post("/api/roommates", headers=headers, json={**ROOMMATE, "name": name})
        self.assertEqual(response.status_code, 201, response.json)
        return response.json["id"]

    def add_bill(self, client, headers):
        response = client.post("/api/bills", headers=headers, json=BILL)
        self.assertEqual(response.status_code, 201, response.json)
        return response.json["id"]

    def test_account_isolation_at_api_and_database(self):
        alice, ah, aid, _ = self.account()
        bob, bh, bid, _ = self.account()
        ar = self.add_roommate(alice, ah, "Alice resident")
        br = self.add_roommate(bob, bh, "Bob resident")
        ab = self.add_bill(alice, ah)
        bb = self.add_bill(bob, bh)
        alice_state = alice.get("/api/state").json
        bob_state = bob.get("/api/state").json
        allocation = alice_state["bills"][0]["allocations"][0]
        self.assertEqual(allocation["amount_cents"], 10001)
        self.assertEqual(allocation["days"], 30)
        self.assertEqual(alice_state["bills"][0]["start"], "2026-01-01")
        self.assertEqual([row["id"] for row in bob_state["roommates"]], [br])
        self.assertEqual([row["id"] for row in bob_state["bills"]], [bb])
        self.assertEqual([row["id"] for row in alice_state["roommates"]], [ar])
        for method, path, data in [
            ("PUT", f"/api/roommates/{ar}", ROOMMATE), ("DELETE", f"/api/roommates/{ar}", None),
            ("PUT", f"/api/bills/{ab}", BILL), ("DELETE", f"/api/bills/{ab}", None),
            ("PATCH", f"/api/allocations/{allocation['id']}", {"paid": True, "owner_id": str(aid)}),
        ]:
            response = bob.open(path, method=method, headers={**bh, "X-User-Id": str(aid)}, json=data)
            self.assertEqual(response.status_code, 404, (path, response.json))
        self.assertEqual(alice.get("/api/state").json, alice_state)

        with connect(self.runtime) as db:
            self.assertIsNone(db.execute("SELECT id FROM bayit.bills").fetchone())
            with self.assertRaises(psycopg.errors.InsufficientPrivilege), db.transaction():
                db.execute("SELECT * FROM auth.users")
        with connect(self.admin) as db:
            for role in ("anon", "authenticated", "service_role"):
                granted = db.execute("SELECT has_schema_privilege(%s, 'bayit', 'USAGE') AS access", (role,)).fetchone()
                self.assertFalse(granted["access"], role)
        with account_connection(self.runtime, None, bid, writable=True) as db:
            self.assertIsNone(db.execute("SELECT id FROM bills WHERE id=?", (ab,)).fetchone())
            self.assertIsNone(db.execute("SELECT id FROM stays WHERE roommate_id=?", (ar,)).fetchone())
            with self.assertRaises(psycopg.errors.InsufficientPrivilege), db:
                db.execute("INSERT INTO roommates(owner_id,name,color) VALUES(?,?,?)", (aid, "Forbidden", "sage"))
            with self.assertRaises(psycopg.errors.ForeignKeyViolation), db:
                db.execute("INSERT INTO stays(roommate_id,start) VALUES(?,?)", (ar, "2026-01-01"))
            with self.assertRaises(psycopg.errors.ForeignKeyViolation), db:
                db.execute("INSERT INTO allocations(bill_id,roommate_id,name,color,days,amount_cents) VALUES(?,?,?,?,?,?)",
                           (bb, ar, "Forbidden", "sage", 1, 1))
            with self.assertRaises(psycopg.errors.InsufficientPrivilege), db:
                db.execute("UPDATE bills SET owner_id=? WHERE id=?", (aid, bb))

    def test_restart_upgrade_and_paid_snapshot(self):
        alice, headers, _, email = self.account()
        roommate_id = self.add_roommate(alice, headers)
        self.add_bill(alice, headers)
        allocation = alice.get("/api/state").json["bills"][0]["allocations"][0]
        mark = alice.patch(f"/api/allocations/{allocation['id']}", headers=headers, json={"paid": True})
        self.assertEqual(mark.status_code, 200, mark.json)
        deleted = alice.delete(f"/api/roommates/{roommate_id}", headers=headers)
        self.assertEqual(deleted.status_code, 200, deleted.json)
        before = alice.get("/api/state").json["bills"]
        self.assertEqual(before[0]["status"], "paid")
        self.assertIsNone(before[0]["allocations"][0]["roommate_id"])
        self.assertEqual(before[0]["allocations"][0]["name"], "Noa")
        self.assertEqual(before[0]["paid_cents"], 10001)
        account_page = alice.get("/account")
        logout_token = re.search(r'name="csrf_token" value="([a-f0-9]+)"', account_page.text).group(1)
        self.assertEqual(alice.post("/auth/logout", data={"csrf_token": logout_token}).status_code, 303)
        self.assertEqual(alice.get("/api/state").status_code, 401)
        login(alice, email)
        self.assertEqual(alice.get("/api/state").json["bills"], before)

        applied = migrate(self.admin)
        self.assertIn("0002_legacy_imports.sql", applied)
        self.assertEqual(migrate(self.admin), [])
        self.run_pg("pg_ctl", "restart", "-D", str(self.data), "-m", "fast", "-l", str(self.log), "-w", "-t", "30",
                    "-o", f"-h 127.0.0.1 -p {self.port}")
        after_restart = self.new_app().test_client()
        login(after_restart, email)
        self.assertEqual(after_restart.get("/api/state").json["bills"], before)

    def test_safe_legacy_import_and_idempotence(self):
        migrate(self.admin)
        target, _, uid, email = self.account()
        other, _, other_uid, second_email = self.account()
        backup = self.root / "legacy.sqlite3"
        legacy = create_app({"TESTING": True, "DATABASE": str(backup)})
        client = legacy.test_client()
        client.get("/")
        with client.session_transaction() as session:
            csrf = {"X-CSRF-Token": session["csrf_token"]}
        rid = self.add_roommate(client, csrf, "Legacy resident")
        self.add_bill(client, csrf)
        allocation = client.get("/api/state").json["bills"][0]["allocations"][0]
        self.assertEqual(client.patch(f"/api/allocations/{allocation['id']}", headers=csrf, json={"paid": True}).status_code, 200)
        self.assertEqual(client.delete(f"/api/roommates/{rid}", headers=csrf).status_code, 200)
        self.add_roommate(client, csrf, "Current resident")
        legacy_state = client.get("/api/state").json
        original = backup.read_bytes()
        preview = import_legacy(self.admin, None, backup, email)
        self.assertEqual(preview["owner_id"], str(uid))
        self.assertEqual(preview["status"], "preview")
        self.assertEqual(target.get("/api/state").json["bills"], [])
        with self.assertRaisesRegex(ValueError, "exact user UUID"):
            import_legacy(self.admin, None, backup, email, apply=True, owner_id=uuid4())
        result = import_legacy(self.admin, None, backup, email, apply=True, owner_id=UUID(preview["owner_id"]))
        self.assertEqual(result["status"], "imported")
        self.assertEqual(import_legacy(self.admin, None, backup, email, apply=True, owner_id=uid)["status"], "already_imported")
        with self.assertRaisesRegex(ValueError, "different account"):
            import_legacy(self.admin, None, backup, second_email)
        self.assertEqual(other.get("/api/state").json["bills"], [])
        bill = target.get("/api/state").json["bills"][0]
        self.assertEqual(bill["paid_cents"], 10001)
        self.assertIsNone(bill["allocations"][0]["roommate_id"])
        self.assertEqual(bill["allocations"][0]["name"], "Legacy resident")
        self.assertEqual(bill["allocations"][0]["paid_at"], legacy_state["bills"][0]["allocations"][0]["paid_at"])
        self.assertEqual(target.get("/api/state").json["roommates"][0]["stays"], legacy_state["roommates"][0]["stays"])
        self.assertEqual(backup.read_bytes(), original)

        invalid = shutil.copyfile(backup, self.root / "out-of-range.sqlite3")
        with closing(sqlite3.connect(invalid)) as sqlite, sqlite:
            sqlite.execute("UPDATE bills SET amount_cents = 1000000001")
        with self.assertRaises(psycopg.errors.CheckViolation):
            import_legacy(self.admin, None, invalid, second_email, apply=True, owner_id=other_uid)
        self.assertEqual(other.get("/api/state").json["roommates"], [])
        self.assertEqual(other.get("/api/state").json["bills"], [])
