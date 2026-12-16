from __future__ import annotations

from sqlalchemy import select

from app.core.config import get_settings
from app.db.models import AppSetting, User
from app.db.security import hash_password
from app.db.session import session_scope
from app.services.auth.accounts import hosted_seed_users, local_reserved_login_ids


def ensure_supabase_bootstrap() -> None:
    """Seed hosted-only bootstrap accounts into Supabase. Never creates local test IDs."""
    settings = get_settings()
    if not settings.uses_supabase:
        return

    local_ids = local_reserved_login_ids(settings)
    seed_users = hosted_seed_users(settings)

    conflicting = [item["login_id"] for item in seed_users if item["login_id"] in local_ids]
    if conflicting:
        raise RuntimeError(
            "Hosted bootstrap login IDs collide with local-only accounts: "
            + ", ".join(sorted(conflicting))
            + ". Update ADMIN_BOOTSTRAP_* / HOSTED_PLAYER_* so they differ from LOCAL_* IDs."
        )

    with session_scope() as session:
        for item in seed_users:
            existing = session.scalar(select(User).where(User.login_id == item["login_id"]))
            if existing is None:
                session.add(
                    User(
                        login_id=item["login_id"],
                        password_hash=hash_password(item["password"]),
                        display_name=item["display_name"],
                        age_band=item["age_band"],
                        role=item["role"],
                        active=True,
                    )
                )

        # Remove previously seeded local-style demo IDs if they were created by older builds.
        legacy_local_ids = {"kid01", "kid02", "local01", "local02", "localadmin"}
        removable = local_ids | legacy_local_ids
        hosted_ids = {item["login_id"] for item in seed_users}
        for login_id in sorted(removable - hosted_ids):
            legacy = session.scalar(select(User).where(User.login_id == login_id))
            if legacy is not None and legacy.role == "player":
                # Only auto-clean known local demo players, never arbitrary hosted players.
                if login_id in {"kid01", "kid02", "local01", "local02"}:
                    session.delete(legacy)

        setting = session.get(AppSetting, "admin_response_email")
        if setting is None:
            session.add(
                AppSetting(
                    key="admin_response_email",
                    value=settings.admin_response_email.strip() or None,
                )
            )
        elif not setting.value and settings.admin_response_email.strip():
            setting.value = settings.admin_response_email.strip()
