from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status

from app.core.config import Settings, get_settings


def _normalize_login(login_id: str) -> str:
    return login_id.strip().lower()


def local_seed_users(settings: Settings | None = None) -> list[dict[str, Any]]:
    config = settings or get_settings()
    return [
        {
            "login_id": _normalize_login(config.local_player_1_login),
            "password": config.local_player_1_password,
            "display_name": config.local_player_1_name,
            "age_band": "12-16",
            "role": "player",
            "active": True,
        },
        {
            "login_id": _normalize_login(config.local_player_2_login),
            "password": config.local_player_2_password,
            "display_name": config.local_player_2_name,
            "age_band": "12-16",
            "role": "player",
            "active": True,
        },
        {
            "login_id": _normalize_login(config.local_admin_username),
            "password": config.local_admin_password,
            "display_name": config.local_admin_display_name,
            "age_band": "admin",
            "role": "admin",
            "active": True,
        },
    ]


def hosted_seed_users(settings: Settings | None = None) -> list[dict[str, Any]]:
    config = settings or get_settings()
    users = [
        {
            "login_id": _normalize_login(config.admin_bootstrap_username) or "admin",
            "password": config.admin_bootstrap_password,
            "display_name": config.admin_bootstrap_display_name,
            "age_band": "admin",
            "role": "admin",
            "active": True,
        }
    ]
    if config.hosted_seed_demo_players:
        users.extend(
            [
                {
                    "login_id": _normalize_login(config.hosted_player_1_login),
                    "password": config.hosted_player_1_password,
                    "display_name": config.hosted_player_1_name,
                    "age_band": "12-16",
                    "role": "player",
                    "active": True,
                },
                {
                    "login_id": _normalize_login(config.hosted_player_2_login),
                    "password": config.hosted_player_2_password,
                    "display_name": config.hosted_player_2_name,
                    "age_band": "12-16",
                    "role": "player",
                    "active": True,
                },
            ]
        )
    return users


def local_reserved_login_ids(settings: Settings | None = None) -> set[str]:
    return {item["login_id"] for item in local_seed_users(settings)}


def hosted_reserved_login_ids(settings: Settings | None = None) -> set[str]:
    config = settings or get_settings()
    reserved = {_normalize_login(config.admin_bootstrap_username) or "admin"}
    reserved.update(
        {
            _normalize_login(config.hosted_player_1_login),
            _normalize_login(config.hosted_player_2_login),
        }
    )
    return {item for item in reserved if item}


def assert_login_id_allowed_for_current_storage(login_id: str) -> None:
    """Prevent local and hosted account namespaces from overlapping."""
    settings = get_settings()
    key = _normalize_login(login_id)
    local_ids = local_reserved_login_ids(settings)
    hosted_ids = hosted_reserved_login_ids(settings)

    overlap = local_ids & hosted_ids
    if overlap:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Local and hosted bootstrap account IDs overlap: "
                + ", ".join(sorted(overlap))
                + ". Keep LOCAL_* and ADMIN_BOOTSTRAP_/HOSTED_PLAYER_* login IDs distinct."
            ),
        )

    if settings.uses_local_storage and key in hosted_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Login ID '{key}' is reserved for the hosted/Supabase environment. "
                "Use a different local test account."
            ),
        )

    if settings.uses_supabase and key in local_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Login ID '{key}' is reserved for local testing only. "
                "Create a different hosted account."
            ),
        )
