"""Render's WSGI entry point. A missing hosted configuration fails closed."""

import os
from pathlib import Path
from urllib.parse import urlsplit

import psycopg

from bayit import create_app
from bayit.postgres import verify_schema


def load_hosted_app():
    keys = ("SECRET_KEY", "SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "BAYIT_DATABASE_URL")
    missing = [key for key in keys if not os.environ.get(key)]
    if missing:
        raise RuntimeError("Set required Render environment variables: " + ", ".join(missing))

    if len(os.environ["SECRET_KEY"]) < 32:
        raise RuntimeError("SECRET_KEY must contain at least 32 characters.")
    supabase_url = os.environ["SUPABASE_URL"].rstrip("/")
    parsed = urlsplit(supabase_url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.path or parsed.query or parsed.fragment:
        raise RuntimeError("SUPABASE_URL must be the HTTPS project origin.")
    publishable_key = os.environ["SUPABASE_PUBLISHABLE_KEY"]
    if not publishable_key.startswith("sb_publishable_"):
        raise RuntimeError("Use the Supabase publishable key (sb_publishable_...), not a privileged key.")

    certificate = os.environ.get("BAYIT_DB_CA_FILE", "/etc/secrets/supabase-ca.crt")
    if not Path(certificate).is_file():
        raise RuntimeError("Install the Supabase database CA certificate and set BAYIT_DB_CA_FILE.")
    dsn = os.environ["BAYIT_DATABASE_URL"]
    try:
        verify_schema(dsn, certificate)
    except psycopg.Error:
        raise RuntimeError("Could not verify the Supabase database connection. Check the runtime DSN, CA and migrations.") from None

    return create_app({
        "ACCOUNT_MODE": True,
        "SESSION_COOKIE_NAME": "__Host-bayit",
        "SESSION_COOKIE_SECURE": True,
        "SUPABASE_URL": supabase_url,
        "SUPABASE_PUBLISHABLE_KEY": publishable_key,
        "POSTGRES_DSN": dsn,
        "POSTGRES_CA": certificate,
    })


app = load_hosted_app()
