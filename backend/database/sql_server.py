"""Explicit SQL Server connection helper.

Importing this module does not connect to SQL Server or execute a query.
Call connect_sql_server() only from code that explicitly needs a connection.
This starter intentionally contains no database query or schema operations.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import pyodbc
from dotenv import load_dotenv


@dataclass(frozen=True)
class SqlServerSettings:
    driver: str
    server: str
    database: str
    auth_mode: str
    username: str | None
    password: str | None
    encrypt: str
    trust_server_certificate: str


def _required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Required SQL Server setting is missing: {name}")
    return value


def get_sql_server_settings() -> SqlServerSettings:
    """Read and validate SQL settings without opening a database connection."""
    load_dotenv()
    auth_mode = os.getenv("SQL_AUTH", "windows").strip().lower()
    if auth_mode not in {"windows", "sql"}:
        raise ValueError("SQL_AUTH must be 'windows' or 'sql'")

    username = os.getenv("SQL_USERNAME", "").strip() or None
    password = os.getenv("SQL_PASSWORD", "") or None
    if auth_mode == "sql" and (not username or not password):
        raise ValueError("SQL_USERNAME and SQL_PASSWORD are required when SQL_AUTH=sql")

    return SqlServerSettings(
        driver=os.getenv("SQL_DRIVER", "ODBC Driver 18 for SQL Server").strip(),
        server=_required_env("SQL_SERVER"),
        database=_required_env("SQL_DATABASE"),
        auth_mode=auth_mode,
        username=username,
        password=password,
        encrypt=os.getenv("SQL_ENCRYPT", "yes").strip(),
        trust_server_certificate=os.getenv(
            "SQL_TRUST_SERVER_CERTIFICATE", "yes"
        ).strip(),
    )


def _odbc_value(value: str) -> str:
    """Brace values so characters like semicolons are passed as literal data."""
    return "{" + value.replace("}", "}}") + "}"


def connect_sql_server() -> pyodbc.Connection:
    """Open a connection only when explicitly called; does not execute SQL."""
    settings = get_sql_server_settings()
    parts = [
        f"DRIVER={_odbc_value(settings.driver)}",
        f"SERVER={_odbc_value(settings.server)}",
        f"DATABASE={_odbc_value(settings.database)}",
        f"Encrypt={settings.encrypt}",
        f"TrustServerCertificate={settings.trust_server_certificate}",
        "Connection Timeout=5",
    ]

    if settings.auth_mode == "windows":
        parts.append("Trusted_Connection=yes")
    else:
        parts.extend(
            [
                f"UID={_odbc_value(settings.username or '')}",
                f"PWD={_odbc_value(settings.password or '')}",
            ]
        )

    return pyodbc.connect(";".join(parts) + ";", autocommit=False)
