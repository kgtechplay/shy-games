from __future__ import annotations

import secrets
from typing import Any, Literal

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.core.config import get_settings
from app.db.models import AppSetting, AuthSession, User
from app.db.security import hash_password, verify_password
from app.db.session import session_scope
from app.schemas.auth import LoginResponse, SessionUser
from app.services.auth.accounts import assert_login_id_allowed_for_current_storage, local_seed_users

security = HTTPBearer(auto_error=False)

UserRole = Literal["player", "admin"]

STATUS_ACTIVE = "active"
STATUS_DRAFT = "draft"


def _bootstrap_local_users() -> dict[str, dict[str, Any]]:
    return {
        item["login_id"]: {
            "password": item["password"],
            "display_name": item["display_name"],
            "age_band": item["age_band"],
            "role": item["role"],
            "active": item.get("active", True),
            "email": None,
            "status": STATUS_ACTIVE,
        }
        for item in local_seed_users()
    }


_LOCAL_USERS: dict[str, dict[str, Any]] = _bootstrap_local_users()
_LOCAL_SESSIONS: dict[str, SessionUser] = {}
_LOCAL_ADMIN_SETTINGS: dict[str, str | None] = {
    "admin_response_email": (get_settings().admin_response_email.strip() or None),
}


def _uses_supabase() -> bool:
    return get_settings().uses_supabase


def _normalize_email(email: str | None) -> str | None:
    if email is None:
        return None
    cleaned = email.strip().lower()
    return cleaned or None


def _to_session_user(login_id: str, record: dict[str, Any]) -> SessionUser:
    return SessionUser(
        login_id=login_id,
        display_name=record["display_name"],
        age_band=record["age_band"],
        role=record.get("role", "player"),
    )


def _user_to_dict(user: User) -> dict[str, Any]:
    return {
        "login_id": user.login_id,
        "display_name": user.display_name,
        "age_band": user.age_band,
        "role": user.role,
        "active": bool(user.active),
        "email": user.email,
        "status": user.status or STATUS_ACTIVE,
    }


def _local_view(login_id: str, record: dict[str, Any]) -> dict[str, Any]:
    return {
        "login_id": login_id,
        "display_name": record["display_name"],
        "age_band": record["age_band"],
        "role": record.get("role", "player"),
        "active": bool(record.get("active", True)),
        "email": record.get("email"),
        "status": record.get("status", STATUS_ACTIVE),
    }


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")


def authenticate_user(login_id: str, password: str) -> SessionUser | None:
    """Return the session user for valid credentials, or None.

    Raises 403 when the credentials are correct but the account is still a draft
    that is waiting for admin approval.
    """
    key = login_id.strip().lower()
    if _uses_supabase():
        with session_scope() as session:
            user = session.scalar(select(User).where(User.login_id == key))
            if user is None or not user.active or not verify_password(password, user.password_hash):
                return None
            view = _user_to_dict(user)
    else:
        record = _LOCAL_USERS.get(key)
        if record is None or not record.get("active", True) or record["password"] != password:
            return None
        view = _local_view(key, record)

    if view["status"] != STATUS_ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is waiting for admin approval. You will get an email once it is approved.",
        )
    return _to_session_user(view["login_id"], view)


def create_session(user: SessionUser) -> LoginResponse:
    access_token = secrets.token_urlsafe(24)
    if _uses_supabase():
        with session_scope() as session:
            db_user = session.scalar(select(User).where(User.login_id == user.login_id))
            if db_user is None:
                raise _not_found()
            session.add(AuthSession(user_id=db_user.id, access_token=access_token))
        return LoginResponse(access_token=access_token, user=user)

    _LOCAL_SESSIONS[access_token] = user
    return LoginResponse(access_token=access_token, user=user)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> SessionUser:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    token = credentials.credentials
    if _uses_supabase():
        with session_scope() as session:
            row = session.scalar(select(AuthSession).where(AuthSession.access_token == token))
            if row is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Session expired or invalid.",
                )
            user = session.get(User, row.user_id)
            if user is None or not user.active or (user.status or STATUS_ACTIVE) != STATUS_ACTIVE:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Session expired or invalid.",
                )
            return _to_session_user(user.login_id, _user_to_dict(user))

    user = _LOCAL_SESSIONS.get(token)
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
    if _uses_supabase():
        with session_scope() as session:
            users = session.scalars(select(User).order_by(User.login_id)).all()
            return [_user_to_dict(user) for user in users]

    return [_local_view(login_id, record) for login_id, record in sorted(_LOCAL_USERS.items())]


def find_user_by_identifier(identifier: str) -> dict[str, Any] | None:
    """Look up a user by username or (case-insensitive) email address."""
    key = identifier.strip().lower()
    if not key:
        return None

    if _uses_supabase():
        with session_scope() as session:
            user = session.scalar(
                select(User).where(or_(User.login_id == key, func.lower(User.email) == key))
            )
            return _user_to_dict(user) if user is not None else None

    for login_id, record in _LOCAL_USERS.items():
        if login_id == key or (record.get("email") or "").lower() == key:
            return _local_view(login_id, record)
    return None


def create_player_user(
    *,
    login_id: str,
    password: str,
    display_name: str,
    age_band: str = "12-16",
    email: str | None = None,
    account_status: str = STATUS_ACTIVE,
) -> dict[str, Any]:
    key = login_id.strip().lower()
    if not key:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Username is required.")
    assert_login_id_allowed_for_current_storage(key)
    normalized_email = _normalize_email(email)

    taken_username = HTTPException(status_code=status.HTTP_409_CONFLICT, detail="That username is already taken.")
    taken_email = HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="That email address is already registered.",
    )

    if _uses_supabase():
        try:
            with session_scope() as session:
                if session.scalar(select(User).where(User.login_id == key)) is not None:
                    raise taken_username
                if (
                    normalized_email
                    and session.scalar(select(User).where(func.lower(User.email) == normalized_email)) is not None
                ):
                    raise taken_email
                user = User(
                    login_id=key,
                    password_hash=hash_password(password),
                    display_name=display_name.strip(),
                    email=normalized_email,
                    age_band=age_band.strip() or "12-16",
                    role="player",
                    status=account_status,
                    active=True,
                )
                session.add(user)
                session.flush()
                return _user_to_dict(user)
        except IntegrityError as exc:  # concurrent signup won the unique index race
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="That username or email address is already registered.",
            ) from exc

    if key in _LOCAL_USERS:
        raise taken_username
    if normalized_email and any(
        (record.get("email") or "").lower() == normalized_email for record in _LOCAL_USERS.values()
    ):
        raise taken_email

    _LOCAL_USERS[key] = {
        "password": password,
        "display_name": display_name.strip(),
        "age_band": age_band.strip() or "12-16",
        "role": "player",
        "active": True,
        "email": normalized_email,
        "status": account_status,
    }
    return _local_view(key, _LOCAL_USERS[key])


def approve_user(login_id: str) -> dict[str, Any]:
    """Move a draft account to active."""
    key = login_id.strip().lower()
    not_pending = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="This account is not waiting for approval.",
    )

    if _uses_supabase():
        with session_scope() as session:
            user = session.scalar(select(User).where(User.login_id == key))
            if user is None:
                raise _not_found()
            if (user.status or STATUS_ACTIVE) != STATUS_DRAFT:
                raise not_pending
            user.status = STATUS_ACTIVE
            session.flush()
            return _user_to_dict(user)

    record = _LOCAL_USERS.get(key)
    if record is None:
        raise _not_found()
    if record.get("status", STATUS_ACTIVE) != STATUS_DRAFT:
        raise not_pending
    record["status"] = STATUS_ACTIVE
    return _local_view(key, record)


def decline_user(login_id: str) -> dict[str, Any]:
    """Remove a draft account so the username and email can be used again."""
    key = login_id.strip().lower()
    not_pending = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Only accounts waiting for approval can be declined.",
    )

    if _uses_supabase():
        with session_scope() as session:
            user = session.scalar(select(User).where(User.login_id == key))
            if user is None:
                raise _not_found()
            if (user.status or STATUS_ACTIVE) != STATUS_DRAFT:
                raise not_pending
            view = _user_to_dict(user)
            session.delete(user)
            return view

    record = _LOCAL_USERS.get(key)
    if record is None:
        raise _not_found()
    if record.get("status", STATUS_ACTIVE) != STATUS_DRAFT:
        raise not_pending
    view = _local_view(key, record)
    del _LOCAL_USERS[key]
    return view


def update_user_password(login_id: str, password: str) -> dict[str, Any]:
    key = login_id.strip().lower()
    if _uses_supabase():
        with session_scope() as session:
            user = session.scalar(select(User).where(User.login_id == key))
            if user is None:
                raise _not_found()
            user.password_hash = hash_password(password)
            session.flush()
            return _user_to_dict(user)

    record = _LOCAL_USERS.get(key)
    if record is None:
        raise _not_found()

    record["password"] = password
    return _local_view(key, record)


def change_own_password(login_id: str, current_password: str, new_password: str) -> None:
    """Change a password after verifying the current one."""
    key = login_id.strip().lower()
    wrong_current = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Current password is incorrect.",
    )
    same_password = HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Your new password must be different from the current one.",
    )

    if _uses_supabase():
        with session_scope() as session:
            user = session.scalar(select(User).where(User.login_id == key))
            if user is None:
                raise _not_found()
            if not verify_password(current_password, user.password_hash):
                raise wrong_current
            if current_password == new_password:
                raise same_password
            user.password_hash = hash_password(new_password)
        return

    record = _LOCAL_USERS.get(key)
    if record is None:
        raise _not_found()
    if record["password"] != current_password:
        raise wrong_current
    if current_password == new_password:
        raise same_password
    record["password"] = new_password


def delete_account(login_id: str, password: str) -> None:
    """Delete a player account after the password is confirmed.

    Admin accounts stay in place so the public deletion page cannot remove
    the operator of the app.
    """
    key = login_id.strip().lower()
    invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Username or password is incorrect.",
    )
    admin_blocked = HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Admin accounts cannot be deleted from this page.",
    )

    if _uses_supabase():
        with session_scope() as session:
            user = session.scalar(select(User).where(User.login_id == key))
            if user is None or not verify_password(password, user.password_hash):
                raise invalid
            if user.role == "admin":
                raise admin_blocked
            session.delete(user)
        return

    record = _LOCAL_USERS.get(key)
    if record is None or record["password"] != password:
        raise invalid
    if record.get("role") == "admin":
        raise admin_blocked
    del _LOCAL_USERS[key]
    stale_tokens = [token for token, user in _LOCAL_SESSIONS.items() if user.login_id == key]
    for token in stale_tokens:
        del _LOCAL_SESSIONS[token]


def get_admin_response_email() -> str | None:
    if _uses_supabase():
        with session_scope() as session:
            setting = session.get(AppSetting, "admin_response_email")
            if setting and isinstance(setting.value, str) and setting.value.strip():
                return setting.value.strip()
            fallback = get_settings().admin_response_email.strip()
            return fallback or None

    value = _LOCAL_ADMIN_SETTINGS.get("admin_response_email")
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def set_admin_response_email(email: str) -> str:
    cleaned = email.strip()
    if _uses_supabase():
        with session_scope() as session:
            setting = session.get(AppSetting, "admin_response_email")
            if setting is None:
                session.add(AppSetting(key="admin_response_email", value=cleaned))
            else:
                setting.value = cleaned
        return cleaned

    _LOCAL_ADMIN_SETTINGS["admin_response_email"] = cleaned
    return cleaned


def get_demo_accounts() -> list[dict[str, Any]]:
    if _uses_supabase():
        with session_scope() as session:
            users = session.scalars(
                select(User)
                .where(User.role == "player", User.status == STATUS_ACTIVE)
                .order_by(User.login_id)
            ).all()
            return [
                {
                    "login_id": user.login_id,
                    "display_name": user.display_name,
                    "role": user.role,
                }
                for user in users
            ]

    return [
        {
            "login_id": login_id,
            "password": values["password"],
            "display_name": values["display_name"],
            "role": values.get("role", "player"),
        }
        for login_id, values in _LOCAL_USERS.items()
        if values.get("role") == "player" and values.get("status", STATUS_ACTIVE) == STATUS_ACTIVE
    ]
