from __future__ import annotations

import secrets
from typing import Any, Literal

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings
from app.schemas.auth import LoginResponse, SessionUser

security = HTTPBearer(auto_error=False)

UserRole = Literal["player", "admin"]


def _bootstrap_users() -> dict[str, dict[str, Any]]:
    settings = get_settings()
    admin_login = settings.admin_bootstrap_username.strip().lower() or "admin"
    users: dict[str, dict[str, Any]] = {
        "kid01": {
            "password": "play123",
            "display_name": "Shyla",
            "age_band": "12-16",
            "role": "player",
            "active": True,
        },
        "kid02": {
            "password": "story123",
            "display_name": "Nya",
            "age_band": "12-16",
            "role": "player",
            "active": True,
        },
        admin_login: {
            "password": settings.admin_bootstrap_password,
            "display_name": settings.admin_bootstrap_display_name,
            "age_band": "admin",
            "role": "admin",
            "active": True,
        },
    }
    return users


_USERS: dict[str, dict[str, Any]] = _bootstrap_users()
_SESSIONS: dict[str, SessionUser] = {}
_ADMIN_SETTINGS: dict[str, str | None] = {
    "admin_response_email": (get_settings().admin_response_email.strip() or None),
}


def _to_session_user(login_id: str, record: dict[str, Any]) -> SessionUser:
    return SessionUser(
        login_id=login_id,
        display_name=record["display_name"],
        age_band=record["age_band"],
        role=record.get("role", "player"),
    )


def authenticate_user(login_id: str, password: str) -> SessionUser | None:
    key = login_id.strip().lower()
    record = _USERS.get(key)
    if record is None or not record.get("active", True) or record["password"] != password:
        return None
    return _to_session_user(key, record)


def create_session(user: SessionUser) -> LoginResponse:
    access_token = secrets.token_urlsafe(24)
    _SESSIONS[access_token] = user
    return LoginResponse(access_token=access_token, user=user)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> SessionUser:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    user = _SESSIONS.get(credentials.credentials)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid.",
        )

    return user


def require_admin(current_user: SessionUser = Depends(get_current_user)) -> SessionUser:
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required.",
        )
    return current_user


def list_users() -> list[dict[str, Any]]:
    return [
        {
            "login_id": login_id,
            "display_name": record["display_name"],
            "age_band": record["age_band"],
            "role": record.get("role", "player"),
            "active": bool(record.get("active", True)),
        }
        for login_id, record in sorted(_USERS.items())
    ]


def create_player_user(
    *,
    login_id: str,
    password: str,
    display_name: str,
    age_band: str = "12-16",
) -> dict[str, Any]:
    key = login_id.strip().lower()
    if not key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Login ID is required.")
    if key in _USERS:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That login ID already exists.")

    _USERS[key] = {
        "password": password,
        "display_name": display_name.strip(),
        "age_band": age_band.strip() or "12-16",
        "role": "player",
        "active": True,
    }
    return {
        "login_id": key,
        "display_name": _USERS[key]["display_name"],
        "age_band": _USERS[key]["age_band"],
        "role": "player",
        "active": True,
    }


def update_user_password(login_id: str, password: str) -> dict[str, Any]:
    key = login_id.strip().lower()
    record = _USERS.get(key)
    if record is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    record["password"] = password
    return {
        "login_id": key,
        "display_name": record["display_name"],
        "age_band": record["age_band"],
        "role": record.get("role", "player"),
        "active": bool(record.get("active", True)),
    }


def get_admin_response_email() -> str | None:
    value = _ADMIN_SETTINGS.get("admin_response_email")
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def set_admin_response_email(email: str) -> str:
    cleaned = email.strip()
    _ADMIN_SETTINGS["admin_response_email"] = cleaned
    return cleaned


def get_demo_accounts() -> list[dict[str, Any]]:
    return [
        {
            "login_id": login_id,
            "password": values["password"],
            "display_name": values["display_name"],
            "role": values.get("role", "player"),
        }
        for login_id, values in _USERS.items()
        if values.get("role") == "player"
    ]
