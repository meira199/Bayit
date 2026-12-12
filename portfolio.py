"""HTTPS entry point for the read-only public portfolio demo."""

from pathlib import Path

from bayit import create_app

app = create_app({
    "DATABASE": str(Path(__file__).resolve().parent / "instance" / "portfolio.sqlite3"),
    "DEMO": True,
    "PUBLIC_DEMO": True,
    "SESSION_COOKIE_SECURE": True,
})
