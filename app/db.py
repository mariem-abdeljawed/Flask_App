from typing import Any

import pyodbc
from flask import current_app


def _build_connection_string() -> str:
    cfg = current_app.config
    server = cfg["DB_HOST"] if not cfg.get("DB_PORT") else f"{cfg['DB_HOST']},{cfg['DB_PORT']}"
    trusted = str(cfg.get("DB_TRUSTED_CONNECTION", "yes")).lower() in {"yes", "true", "1"}

    parts = [
        f"DRIVER={{{cfg['DB_DRIVER']}}}",
        f"SERVER={server}",
        f"DATABASE={cfg['DB_NAME']}",
        f"TrustServerCertificate={cfg['DB_TRUST_SERVER_CERTIFICATE']}",
    ]

    if trusted:
        parts.append("Trusted_Connection=yes")
    else:
        parts.append(f"UID={cfg['DB_USER']}")
        parts.append(f"PWD={cfg['DB_PASSWORD']}")

    return (
        ";".join(parts) + ";"
    )


def fetch_all(query: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    connection_string = _build_connection_string()
    with pyodbc.connect(connection_string) as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        columns = [column[0] for column in cursor.description]
        rows = cursor.fetchall()
    return [dict(zip(columns, row)) for row in rows]
