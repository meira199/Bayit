import re
import unittest
from unittest.mock import patch
from uuid import uuid4

from bayit import create_app
from bayit.auth import AuthError


class FakeAuth:
    """Supabase Auth responses for tests that don't send real email or access cloud accounts."""

    def __init__(self):
        self.users = {}
        self.passwords = {}
        self.access = {}
        self.refresh = {}
        self.recovery = set()

    def add(self, email, password="initial-password", *, confirmed=True, uid=None):
        self.users[email] = {"id": str(uid or uuid4()), "email": email,
                             "email_confirmed_at": "2026-01-01T00:00:00Z" if confirmed else None}
        self.passwords[email] = password
        return self.users[email]["id"]

    def tokens(self, email):
        access, refresh = uuid4().hex, uuid4().hex
        self.access[access] = email
        self.refresh[refresh] = email
        return {"access_token": access, "refresh_token": refresh, "user": self.users[email]}

    def __call__(self, method, path, *, data=None, token=None):
        email = (data or {}).get("email")
        if (method, path) == ("POST", "/signup"):
            if email in self.users:
                raise AuthError(422, "user_already_exists")
            self.add(email, data["password"], confirmed=False)
            return {"user": self.users[email]}
        if (method, path) == ("POST", "/token?grant_type=password"):
            if self.passwords.get(email) != data["password"] or email not in self.users:
                raise AuthError(400, "invalid_credentials")
            if not self.users[email]["email_confirmed_at"]:
                raise AuthError(400, "email_not_confirmed")
            return self.tokens(email)
        if (method, path) == ("POST", "/token?grant_type=refresh_token"):
            email = self.refresh.pop(data["refresh_token"], None)
            if not email:
                raise AuthError(400, "refresh_token_not_found")
            return self.tokens(email)
        if (method, path) == ("POST", "/recover"):
            if email in self.users:
                self.recovery.add(email)
            return {}
        if (method, path) == ("POST", "/verify"):
            if email not in self.users or data["token"] != "123456":
                raise AuthError(403, "otp_expired")
            if data["type"] == "email":
                self.users[email]["email_confirmed_at"] = "2026-01-01T00:00:00Z"
            elif data["type"] == "recovery" and email in self.recovery:
                self.recovery.remove(email)
            else:
                raise AuthError(403, "otp_expired")
            return self.tokens(email)
        email = self.access.get(token)
        if not email:
            raise AuthError(401, "bad_jwt")
        if (method, path) == ("GET", "/user"):
            return self.users[email]
        if (method, path) == ("PUT", "/user"):
            self.passwords[email] = data["password"]
            return self.users[email]
        if method == "POST" and path.startswith("/logout?scope="):
            self.access.pop(token)
            if path.endswith("global"):
                self.refresh = {key: owner for key, owner in self.refresh.items() if owner != email}
            return {}
        raise AssertionError(f"Unexpected fake Auth request: {method} {path}")


def form_post(client, path, **data):
    page = client.get(path)
    token = re.search(r'name="csrf_token" value="([a-f0-9]+)"', page.text).group(1)
    return client.post(path, data={"csrf_token": token, **data})


def login(client, email, password="initial-password"):
    response = form_post(client, "/auth/login", email=email, password=password)
    if response.status_code != 303:
        raise AssertionError(f"Expected login redirect, got {response.status_code}")
    page = client.get("/")
    token = re.search(r'name="csrf-token" content="([a-f0-9]+)"', page.text).group(1)
    return {"X-CSRF-Token": token}


class AccountTests(unittest.TestCase):
    def setUp(self):
        self.auth = FakeAuth()
        patcher = patch("bayit.auth.call_auth", self.auth)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.app = create_app({"TESTING": True, "ACCOUNT_MODE": True, "SECRET_KEY": "test-secret"})
        self.client = self.app.test_client()

    def test_anonymous_data_and_forms_are_protected(self):
        self.assertEqual(self.client.get("/").location, "/auth/login")
        self.assertEqual(self.client.get("/api/state").status_code, 401)
        self.assertEqual(self.client.post("/api/roommates", json={}).status_code, 401)
        self.assertEqual(self.client.get("/account").location, "/auth/login")
        self.assertEqual(self.client.post("/auth/register", data={"csrf_token": "invalid"}).status_code, 403)
        self.assertEqual(self.client.get("/healthz").status_code, 200)

    def test_signup_confirmation_account_and_logout(self):
        email = "register@example.test"
        result = form_post(self.client, "/auth/register", email=email, password="initial-password")
        self.assertEqual(result.location, "/auth/verify-email")
        rejected = form_post(self.client, "/auth/login", email=email, password="initial-password")
        self.assertEqual(rejected.status_code, 401)
        self.assertEqual(form_post(self.client, "/auth/verify-email", email=email, code="000000").status_code, 400)
        self.assertEqual(form_post(self.client, "/auth/verify-email", email=email, code="123456").location, "/")
        account = self.client.get("/account")
        self.assertIn(email, account.text)
        self.assertEqual(account.headers["Cache-Control"], "no-store")
        csrf = re.search(r'name="csrf_token" value="([a-f0-9]+)"', account.text).group(1)
        self.assertEqual(self.client.post("/auth/logout", data={"csrf_token": csrf}).location, "/auth/login")
        self.assertEqual(self.client.get("/api/state").status_code, 401)

    def test_password_reset_consumes_recovery_code_and_rejects_old_password(self):
        email = "reset@example.test"
        self.auth.add(email)
        result = form_post(self.client, "/auth/forgot-password", email=email)
        self.assertEqual(result.location, "/auth/reset-password")
        fields = {"email": email, "code": "123456", "password": "changed-password"}
        mismatch = form_post(self.client, "/auth/reset-password", confirm_password="mismatch", **fields)
        self.assertEqual(mismatch.status_code, 400)
        self.assertEqual(form_post(self.client, "/auth/reset-password", confirm_password="changed-password", **fields).location,
                         "/auth/login")
        self.assertEqual(form_post(self.client, "/auth/reset-password", confirm_password="changed-password", **fields).status_code, 400)
        self.assertEqual(form_post(self.client, "/auth/login", email=email, password="initial-password").status_code, 401)
        login(self.client, email, "changed-password")
        self.assertIn(email, self.client.get("/account").text)

    def test_supabase_token_refresh_preserves_csrf_and_account(self):
        email = "refresh@example.test"
        self.auth.add(email)
        before = login(self.client, email)
        with self.client.session_transaction() as session:
            prior_access = session["supabase"]["access"]
        self.auth.access.pop(prior_access)
        self.assertIn(email, self.client.get("/account").text)
        with self.client.session_transaction() as session:
            self.assertNotEqual(session["supabase"]["access"], prior_access)
            self.assertEqual(session["csrf_token"], before["X-CSRF-Token"])
