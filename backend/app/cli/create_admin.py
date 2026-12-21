"""Create the first admin user without hardcoded credentials.

Usage:
    python -m app.cli.create_admin

Reads ADMIN_EMAIL, ADMIN_PASSWORD and ADMIN_FULL_NAME when those environment
variables are set. Otherwise prompts interactively. The password is never printed.
"""

from __future__ import annotations

import getpass
import os
import sys

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.modules.auth.service import admin_account_exists, create_admin_user


def _read_value(env_name: str, prompt: str, *, secret: bool = False) -> str:
    env_value = os.getenv(env_name, "").strip()
    if env_value:
        return env_value
    if secret:
        return getpass.getpass(prompt).strip()
    return input(prompt).strip()


def main() -> int:
    email = _read_value("ADMIN_EMAIL", "Admin email: ")
    full_name = _read_value("ADMIN_FULL_NAME", "Admin full name: ")
    password = _read_value("ADMIN_PASSWORD", "Admin password: ", secret=True)
    confirm = os.getenv("ADMIN_PASSWORD") or getpass.getpass("Confirm admin password: ")

    if not email or not full_name or not password:
        print("Email, full name and password are required.", file=sys.stderr)
        return 1
    if password != confirm.strip():
        print("Passwords do not match.", file=sys.stderr)
        return 1
    if len(password) < 8 or len(password) > 72:
        print("Password must be between 8 and 72 characters.", file=sys.stderr)
        return 1

    db: Session = SessionLocal()
    try:
        if admin_account_exists(db):
            print("An admin account already exists.", file=sys.stderr)
            return 1
        user = create_admin_user(db, email=email, password=password, full_name=full_name)
    except ValueError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    finally:
        db.close()

    print(f"Admin user created: {user.email}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
