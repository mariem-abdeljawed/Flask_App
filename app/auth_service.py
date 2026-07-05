import json
from pathlib import Path
from typing import Any

from flask import current_app
from werkzeug.security import check_password_hash, generate_password_hash


def _store_path() -> Path:
    configured = current_app.config.get("AUTH_STORE_PATH", "")
    if configured:
        return Path(configured)
    return Path(current_app.root_path).parent / "users.json"


def _read_store() -> dict[str, Any]:
    path = _store_path()
    if not path.exists():
        return {"users": []}
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"users": []}


def _write_store(data: dict[str, Any]) -> None:
    path = _store_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=True, indent=2)


def init_auth_store() -> None:
    data = _read_store()
    users = data.get("users", [])
    admin_username = current_app.config.get("ADMIN_USERNAME", "admin")
    admin_password = current_app.config.get("ADMIN_PASSWORD", "admin123")

    if not any(u.get("username") == admin_username for u in users):
        users.append(
            {
                "username": admin_username,
                "email": "",
                "password_hash": generate_password_hash(admin_password),
                "role": "admin",
                "is_verified": True,
            }
        )
        data["users"] = users
        _write_store(data)


def create_user(
    username: str,
    email: str,
    password: str,
    role: str = "user",
    *,
    mark_verified: bool = False,
) -> tuple[bool, str]:
    username = username.strip()
    email = email.strip().lower()
    if len(username) < 3:
        return False, "Le username doit contenir au moins 3 caracteres."
    if "@" not in email or "." not in email:
        return False, "Email invalide."
    if len(password) < 4:
        return False, "Le mot de passe doit contenir au moins 4 caracteres."

    data = _read_store()
    users = data.get("users", [])
    if any(u.get("username") == username for u in users):
        return False, "Ce username existe deja."
    if any((u.get("email") or "").lower() == email for u in users if u.get("email")):
        return False, "Cet email existe deja."

    verified = role == "admin" or mark_verified
    users.append(
        {
            "username": username,
            "email": email,
            "password_hash": generate_password_hash(password),
            "role": role,
            "is_verified": verified,
        }
    )
    data["users"] = users
    _write_store(data)
    return True, "Compte cree."


def authenticate_user(username: str, password: str) -> dict[str, str] | None:
    data = _read_store()
    for user in data.get("users", []):
        if user.get("username") == username and check_password_hash(user.get("password_hash", ""), password):
            return {
                "username": user.get("username", ""),
                "email": user.get("email", ""),
                "role": user.get("role", "user"),
                "is_verified": bool(user.get("is_verified", False)),
            }
    return None


def get_user_by_username(username: str) -> dict[str, Any] | None:
    data = _read_store()
    for user in data.get("users", []):
        if user.get("username") == username:
            return user
    return None


def set_user_verified(username: str) -> bool:
    data = _read_store()
    users = data.get("users", [])
    for user in users:
        if user.get("username") == username:
            user["is_verified"] = True
            data["users"] = users
            _write_store(data)
            return True
    return False


def list_users_safe() -> list[dict[str, Any]]:
    data = _read_store()
    out: list[dict[str, Any]] = []
    for u in data.get("users", []):
        out.append(
            {
                "username": u.get("username", ""),
                "email": u.get("email", ""),
                "role": u.get("role", "user"),
                "is_verified": bool(u.get("is_verified", False)),
            }
        )
    return sorted(out, key=lambda x: str(x.get("username", "")).lower())


def delete_user(username: str) -> bool:
    data = _read_store()
    users = data.get("users", [])
    kept = [u for u in users if u.get("username") != username]
    if len(kept) == len(users):
        return False
    data["users"] = kept
    _write_store(data)
    return True
