"""MySQL database connection helper loaded from environment variables."""

import os
from pathlib import Path

import mysql.connector

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_ENV_PATH = _PROJECT_ROOT / ".env"


def _load_env_file(env_path: Path = _ENV_PATH) -> None:
    """Populate os.environ from .env or Streamlit secrets without overriding existing vars."""
    if env_path.exists():
        for raw_line in env_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key:
                os.environ.setdefault(key, value)

    try:
        import streamlit as st

        secrets = getattr(st, "secrets", None)
        if secrets is not None:
            for key in (
                "DB_HOST",
                "DB_PORT",
                "DB_USER",
                "DB_PASSWORD",
                "DB_NAME",
                "ADMIN_USERNAME",
                "ADMIN_PASSWORD",
            ):
                if key not in os.environ and key in secrets:
                    os.environ[key] = str(secrets[key])
    except Exception:
        pass


def get_connection():
    """Create and return a MySQL connection using environment configuration."""
    _load_env_file()

    host = os.getenv("DB_HOST", "localhost")
    try:
        port = int(os.getenv("DB_PORT", "3306"))
    except ValueError:
        port = 3306
    user = os.getenv("DB_USER")
    password = os.getenv("DB_PASSWORD")
    database = os.getenv("DB_NAME")

    if not all([user, password, database]):
        print("Database Connection Error: Missing DB_USER, DB_PASSWORD, or DB_NAME in environment/.env.")
        return None

    try:
        connection = mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
            connection_timeout=5,
        )
        return connection
    except mysql.connector.Error as error:
        print("Database Connection Error:", error)
        return None
