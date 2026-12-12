import os
import secrets
from datetime import date, timedelta
from pathlib import Path
from flask import Flask, jsonify, render_template, request, session
from flask import redirect, url_for
from flask.json.provider import DefaultJSONProvider
from werkzeug.exceptions import HTTPException
from .db import init_db


class BayitJSON(DefaultJSONProvider):
    @staticmethod
    def default(value):
        if isinstance(value, date):
            return value.isoformat()
        return DefaultJSONProvider.default(value)


def create_app(config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.json = BayitJSON(app)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DATABASE=str(Path(app.instance_path) / "bayit.sqlite3"), DEMO=False, PUBLIC_DEMO=False,
        ACCOUNT_MODE=False,
        MAX_CONTENT_LENGTH=64 * 1024, SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax", PERMANENT_SESSION_LIFETIME=timedelta(days=7),
        SESSION_REFRESH_EACH_REQUEST=False,
    )
    if config:
        app.config.update(config)
    init_db(app)
    from .routes import api, seed_demo
    app.register_blueprint(api)
    from .auth import AuthError, auth, verified_account
    if app.config["ACCOUNT_MODE"]:
        app.register_blueprint(auth)

    @app.errorhandler(AuthError)
    def auth_unavailable(error):
        message = "שירות ההתחברות אינו זמין כרגע. נסו שוב בעוד רגע."
        if request.path.startswith("/api/"):
            return jsonify(error=message), 503
        from .auth import render_auth
        return render_auth("login", error=message, status=503)

    @app.before_request
    def protect_writes():
        if request.path.startswith("/api/") and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            if app.config["PUBLIC_DEMO"]:
                return jsonify(error="גרסת ההדגמה הציבורית זמינה לצפייה בלבד."), 403
            expected = session.get("csrf_token", "")
            supplied = request.headers.get("X-CSRF-Token", "")
            if not expected or not secrets.compare_digest(expected.encode(), supplied.encode()):
                if app.config["ACCOUNT_MODE"] and not session.get("supabase"):
                    return jsonify(error="כדי להמשיך יש להתחבר לחשבון."), 401
                return jsonify(error="תוקף החיבור פג. יש לרענן את העמוד ולנסות שוב."), 403

    @app.after_request
    def response_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; "
            "frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
        if request.path.startswith(("/api/", "/auth/")) or request.path in {"/", "/account"}:
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(ValueError)
    def validation_error(error):
        return jsonify(error=str(error)), 400

    @app.errorhandler(HTTPException)
    def http_error(error):
        if request.path.startswith("/api/"):
            return jsonify(error={404: "הרשומה לא נמצאה.", 400: "הבקשה אינה תקינה.",
                                  413: "הבקשה גדולה מדי."}.get(error.code, "לא ניתן לבצע את הפעולה.")), error.code
        return error

    @app.get("/")
    def index():
        user = None
        if app.config["ACCOUNT_MODE"]:
            user = verified_account()
            if user is None:
                return redirect(url_for("auth.login"))
        session.setdefault("csrf_token", secrets.token_hex(32))
        return render_template("index.html", csrf_token=session["csrf_token"],
                               public_demo=app.config["PUBLIC_DEMO"], account=user)

    @app.get("/healthz")
    def health():
        return "ok\n"

    @app.cli.command("seed-demo")
    def seed_command():
        """Add demonstration data only to a completely empty database."""
        if app.config["ACCOUNT_MODE"]:
            raise SystemExit("Load account demo data from its own dashboard.")
        seed_demo()
        print("Demo data ready.")

    if app.config["DEMO"]:
        with app.app_context():
            seed_demo()
    return app
