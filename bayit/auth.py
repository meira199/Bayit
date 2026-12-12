"""Email/password authentication backed by Supabase Auth's HTTPS API."""

import re
import secrets
from functools import wraps
from uuid import UUID

import psycopg
import requests
from flask import (Blueprint, current_app, flash, g, jsonify, redirect,
                   render_template, request, session, url_for)

from .postgres import account_connection

auth = Blueprint("auth", __name__)


class AuthError(Exception):
    def __init__(self, status, code=None):
        self.status = status
        self.code = code


def call_auth(method, path, *, data=None, token=None):
    headers = {"apikey": current_app.config["SUPABASE_PUBLISHABLE_KEY"]}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        response = requests.request(
            method, current_app.config["SUPABASE_URL"] + "/auth/v1" + path,
            json=data, headers=headers, timeout=(4, 8), allow_redirects=False,
        )
    except requests.RequestException:
        raise AuthError(503) from None

    if not response.content and response.ok:
        return {}
    try:
        result = response.json()
    except ValueError:
        raise AuthError(503) from None
    if not isinstance(result, dict):
        raise AuthError(503)
    if not 200 <= response.status_code < 300:
        raise AuthError(response.status_code, result.get("error_code"))
    return result


def set_login(tokens):
    access = tokens.get("access_token")
    refresh = tokens.get("refresh_token")
    if not isinstance(access, str) or not access or not isinstance(refresh, str) or not refresh:
        raise AuthError(503)
    session.clear()
    session.permanent = True
    session["supabase"] = {"access": access, "refresh": refresh}


def parse_account(user):
    try:
        user_id = UUID(user["id"])
        email = user["email"]
        if not isinstance(email, str) or not email or not user.get("email_confirmed_at"):
            raise AuthError(401)
        return {"id": user_id, "email": email}
    except (ValueError, TypeError, KeyError, AttributeError):
        raise AuthError(503) from None


def verified_account():
    if "account" in g:
        return g.account
    g.account = None
    tokens = session.get("supabase")
    if not tokens:
        return None

    try:
        try:
            user = call_auth("GET", "/user", token=tokens["access"])
        except AuthError as error:
            if error.status not in {401, 403}:
                raise
            refreshed = call_auth("POST", "/token?grant_type=refresh_token", data={"refresh_token": tokens["refresh"]})
            # Preserve the form token while rotating the Supabase tokens.
            csrf = session.get("csrf_token")
            set_login(refreshed)
            if csrf:
                session["csrf_token"] = csrf
            user = refreshed.get("user", {})
        g.account = parse_account(user)
    except AuthError as error:
        if error.status in {400, 401, 403, 422}:
            session.clear()
            return None
        raise AuthError(503) from None
    return g.account


def account_api(view):
    @wraps(view)
    def scoped_view(*args, **kwargs):
        if not current_app.config["ACCOUNT_MODE"]:
            return view(*args, **kwargs)
        account = verified_account()
        if account is None:
            return jsonify(error="כדי להמשיך יש להתחבר לחשבון."), 401
        config = current_app.config
        try:
            writable = request.method not in {"GET", "HEAD", "OPTIONS"}
            with account_connection(config["POSTGRES_DSN"], config["POSTGRES_CA"],
                                    account["id"], writable=writable) as database:
                g.db = database
                try:
                    return view(*args, **kwargs)
                finally:
                    g.pop("db", None)
        except psycopg.Error as error:
            current_app.logger.error("Account database operation failed (%s)", type(error).__name__)
            return jsonify(error="מסד הנתונים אינו זמין כרגע. נסו שוב בעוד רגע."), 503
    return scoped_view


@auth.before_request
def protect_forms():
    if request.method != "POST":
        return None
    csrf = session.get("csrf_token", "")
    supplied = request.form.get("csrf_token", "")
    if not csrf or not secrets.compare_digest(csrf.encode(), supplied.encode()):
        return render_auth("login", error="תוקף הטופס פג. אפשר לנסות שוב.", status=403)
    return None


def render_auth(mode, *, error=None, email=None, status=200):
    session.setdefault("csrf_token", secrets.token_hex(32))
    return render_template("auth.html", mode=mode, error=error,
                           email=email or session.get("pending_email", ""),
                           csrf_token=session["csrf_token"]), status


def email_value():
    email = request.form.get("email", "").strip().lower()
    if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("יש להזין כתובת דוא״ל תקינה.")
    return email


def password_value(*, new=False):
    password = request.form.get("password", "")
    if not password or len(password.encode("utf-8")) > 72 or (new and len(password) < 8):
        raise ValueError("יש לבחור סיסמה של לפחות 8 תווים ובאורך של עד 72 בתים." if new else "יש להזין סיסמה תקינה.")
    return password


def code_value():
    code = request.form.get("code", "").strip()
    if not re.fullmatch(r"[0-9]{6,10}", code):
        raise ValueError("יש להזין את הקוד המספרי שקיבלת בדוא״ל.")
    return code


def auth_message(error, mode):
    if error.status == 429:
        return "בוצעו יותר מדי ניסיונות. נסו שוב בעוד כמה דקות."
    if error.status >= 500 or error.code == "email_address_not_authorized":
        return "שירות ההתחברות או הדוא״ל אינו זמין כרגע. נסו שוב מאוחר יותר."
    if error.code == "email_not_confirmed":
        return "יש לאמת את כתובת הדוא״ל עם הקוד שקיבלת לפני ההתחברות."
    if error.code == "weak_password":
        return "הסיסמה לא עומדת בדרישות האבטחה. בחרו סיסמה חזקה יותר."
    if error.code == "same_password":
        return "בחרו סיסמה שונה מהסיסמה הנוכחית והזמינו קוד חדש."
    if mode in {"verify", "reset"}:
        return "הקוד אינו תקין או שפג תוקפו. בדקו את ההודעה או בקשו קוד חדש."
    if mode == "login":
        return "כתובת הדוא״ל או הסיסמה אינן נכונות."
    return "לא ניתן להשלים את הפעולה כרגע. בדקו את הפרטים ונסו שוב."


@auth.route("/auth/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_auth("login")
    email = request.form.get("email", "")
    try:
        email = email_value()
        tokens = call_auth("POST", "/token?grant_type=password",
                           data={"email": email, "password": password_value()})
        parse_account(tokens.get("user", {}))
        set_login(tokens)
    except ValueError as error:
        return render_auth("login", email=email, error=str(error), status=400)
    except AuthError as error:
        return render_auth("login", email=email, error=auth_message(error, "login"), status=401 if error.status < 500 else 503)
    return redirect(url_for("index"), code=303)


@auth.route("/auth/register", methods=["GET", "POST"])
def register():
    if request.method == "GET":
        return render_auth("register")
    email = request.form.get("email", "")
    try:
        email = email_value()
        call_auth("POST", "/signup", data={"email": email, "password": password_value(new=True)})
    except ValueError as error:
        return render_auth("register", email=email, error=str(error), status=400)
    except AuthError as error:
        if error.code not in {"user_already_exists", "email_exists"}:
            return render_auth("register", email=email, error=auth_message(error, "register"), status=400 if error.status < 500 else 503)
    session["pending_email"] = email
    flash("אישור ההרשמה מתבצע באמצעות הקוד שנשלח לדוא״ל. אם כבר יש לך חשבון, אפשר להתחבר במסך הכניסה.")
    return redirect(url_for("auth.verify_email"), code=303)


@auth.route("/auth/verify-email", methods=["GET", "POST"])
def verify_email():
    if request.method == "GET":
        return render_auth("verify")
    email = request.form.get("email", "")
    try:
        email = email_value()
        tokens = call_auth("POST", "/verify", data={"type": "email", "email": email, "token": code_value()})
        parse_account(tokens.get("user", {}))
        set_login(tokens)
    except ValueError as error:
        return render_auth("verify", email=email, error=str(error), status=400)
    except AuthError as error:
        return render_auth("verify", email=email, error=auth_message(error, "verify"), status=400 if error.status < 500 else 503)
    return redirect(url_for("index"), code=303)


@auth.route("/auth/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "GET":
        return render_auth("forgot")
    email = request.form.get("email", "")
    try:
        email = email_value()
        call_auth("POST", "/recover", data={"email": email})
    except ValueError as error:
        return render_auth("forgot", email=email, error=str(error), status=400)
    except AuthError as error:
        # Avoid revealing whether an address has an account.
        if error.status >= 500:
            return render_auth("forgot", email=email, error=auth_message(error, "forgot"), status=503)
    session["pending_email"] = email
    flash("אם הכתובת רשומה, יישלח אליה קוד לאיפוס הסיסמה.")
    return redirect(url_for("auth.reset_password"), code=303)


@auth.route("/auth/reset-password", methods=["GET", "POST"])
def reset_password():
    if request.method == "GET":
        return render_auth("reset")
    email = request.form.get("email", "")
    try:
        email = email_value()
        password = password_value(new=True)
        if password != request.form.get("confirm_password"):
            raise ValueError("הסיסמאות אינן תואמות.")
        tokens = call_auth("POST", "/verify", data={"type": "recovery", "email": email, "token": code_value()})
        user = parse_account(tokens.get("user", {}))
        if user["email"].lower() != email:
            raise AuthError(401)
        access = tokens.get("access_token")
        if not isinstance(access, str) or not access:
            raise AuthError(503)
        call_auth("PUT", "/user", token=access, data={"password": password})
    except ValueError as error:
        return render_auth("reset", email=email, error=str(error), status=400)
    except AuthError as error:
        return render_auth("reset", email=email, error=auth_message(error, "reset"), status=400 if error.status < 500 else 503)
    revoke_session(access, "global")
    session.clear()
    flash("הסיסמה עודכנה. אפשר להתחבר עם הסיסמה החדשה.")
    return redirect(url_for("auth.login"), code=303)


def revoke_session(token, scope):
    try:
        call_auth("POST", f"/logout?scope={scope}", token=token)
    except AuthError:
        current_app.logger.warning("Supabase session revocation could not be confirmed.")


@auth.get("/account")
def account():
    user = verified_account()
    if user is None:
        return redirect(url_for("auth.login"))
    return render_auth("account", email=user["email"])


@auth.post("/auth/logout")
def logout():
    try:
        verified_account()
        tokens = session.get("supabase")
        if tokens:
            revoke_session(tokens["access"], "local")
    except AuthError:
        current_app.logger.warning("Supabase session revocation could not be confirmed.")
    session.clear()
    flash("התנתקת מהחשבון במכשיר הזה.")
    return redirect(url_for("auth.login"), code=303)
