import secrets
from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.schemas.auth import LoginResponse, SessionUser

security = HTTPBearer(auto_error=False)

_DEMO_USERS: dict[str, dict[str, str]] = {
    "kid01": {
        "password": "play123",
        "display_name": "Aarav",
        "age_band": "12-16",
    },
    "kid02": {
        "password": "story123",
        "display_name": "Mira",
        "age_band": "12-16",
    },
}

_SESSIONS: dict[str, SessionUser] = {}


def authenticate_user(login_id: str, password: str) -> SessionUser | None:
    record = _DEMO_USERS.get(login_id.strip().lower())
    if record is None or record["password"] != password:
        return None

    return SessionUser(
        login_id=login_id.strip().lower(),
        display_name=record["display_name"],
        age_band=record["age_band"],
    )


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


def get_demo_accounts() -> list[dict[str, Any]]:
    return [
        {"login_id": login_id, "password": values["password"], "display_name": values["display_name"]}
        for login_id, values in _DEMO_USERS.items()
    ]
