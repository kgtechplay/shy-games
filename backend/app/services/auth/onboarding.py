"""Sign-up, approval, and forgot-password flows (the parts that send email)."""

from __future__ import annotations

import logging
import secrets
import time
from typing import Any

from fastapi import HTTPException, status

from app.core.config import get_settings
from app.schemas.auth import MessageResponse, SignupRequest, SignupResponse
from app.schemas.email import EmailContentKind, EmailContentSendRequest
from app.services.auth import service as auth_service
from app.services.email.client import EmailConfigurationError, EmailDeliveryError
from app.services.email.service import send_content_email

logger = logging.getLogger(__name__)

RESET_COOLDOWN_SECONDS = 60
_LAST_RESET_REQUEST: dict[str, float] = {}

# No look-alike characters (0/O, 1/l/I) so the emailed password is easy to type.
_PASSWORD_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"

RESET_MESSAGE = (
    "If that account exists and has an email address on file, we have emailed a new temporary "
    "password to it. Sign in with it, then use Change Password to choose your own."
)


def generate_temporary_password(length: int = 12) -> str:
    while True:
        candidate = "".join(secrets.choice(_PASSWORD_ALPHABET) for _ in range(length))
        if (
            any(char.islower() for char in candidate)
            and any(char.isupper() for char in candidate)
            and any(char.isdigit() for char in candidate)
        ):
            return candidate


def _login_url() -> str:
    return get_settings().frontend_base_url.rstrip("/") + "/"


def submit_signup(payload: SignupRequest) -> SignupResponse:
    login_id = payload.login_id.strip().lower()
    auth_service.create_player_user(
        login_id=login_id,
        password=payload.password,
        display_name=login_id,
        email=str(payload.email),
        account_status=auth_service.STATUS_DRAFT,
    )
    return SignupResponse(
        message=(
            "Thanks for signing up! Your account is waiting for admin approval. "
            "You will get an email as soon as it is ready."
        ),
    )


def approve_signup(login_id: str) -> tuple[dict[str, Any], str]:
    """Approve a draft account and email the user. Returns (user, email_status)."""
    user = auth_service.approve_user(login_id)
    return user, _send_account_approved_email(user)


def _send_account_approved_email(user: dict[str, Any]) -> str:
    if not user.get("email"):
        return "no email address on file"
    try:
        send_content_email(
            EmailContentSendRequest(
                to=[user["email"]],
                content_kind=EmailContentKind.ACCOUNT_APPROVED,
                context={
                    "display_name": user["display_name"],
                    "login_id": user["login_id"],
                    "login_url": _login_url(),
                },
            )
        )
    except EmailConfigurationError as exc:
        return f"email is not configured: {exc}"
    except EmailDeliveryError as exc:
        logger.warning("Approval email to %s failed: %s", user["login_id"], exc)
        return f"delivery failed: {exc}"
    return "sent"


def request_password_reset(identifier: str) -> MessageResponse:
    """Email a random temporary password to the account that matches the identifier.

    The reply is intentionally the same whether or not an account matched, so the
    endpoint cannot be used to discover which usernames or emails exist.
    """
    key = identifier.strip().lower()
    now = time.monotonic()
    last = _LAST_RESET_REQUEST.get(key)
    if last is not None and now - last < RESET_COOLDOWN_SECONDS:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Please wait a minute before asking for another password reset.",
        )
    _LAST_RESET_REQUEST[key] = now

    user = auth_service.find_user_by_identifier(key)
    if (
        user is None
        or not user.get("email")
        or not user.get("active")
        or user.get("status") != auth_service.STATUS_ACTIVE
    ):
        return MessageResponse(message=RESET_MESSAGE)

    temporary_password = generate_temporary_password()
    # Email first: if delivery fails the existing password keeps working.
    try:
        send_content_email(
            EmailContentSendRequest(
                to=[user["email"]],
                content_kind=EmailContentKind.PASSWORD_RESET,
                context={
                    "display_name": user["display_name"],
                    "login_id": user["login_id"],
                    "temporary_password": temporary_password,
                    "login_url": _login_url(),
                },
            )
        )
    except (EmailConfigurationError, EmailDeliveryError) as exc:
        logger.warning("Password reset email for %s failed: %s", user["login_id"], exc)
        _LAST_RESET_REQUEST.pop(key, None)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="We could not send the email right now. Your password was not changed. Please try again later or contact the admin.",
        ) from exc

    auth_service.update_user_password(user["login_id"], temporary_password)
    return MessageResponse(message=RESET_MESSAGE)
