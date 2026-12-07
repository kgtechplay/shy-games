from __future__ import annotations

import smtplib
from email.message import EmailMessage

from app.core.config import Settings, get_settings


class EmailConfigurationError(RuntimeError):
    """Raised when Gmail settings are missing or email is disabled."""


class EmailDeliveryError(RuntimeError):
    """Raised when the SMTP send fails."""


_PLACEHOLDER_MARKERS = (
    "your-gmail",
    "your-gmail-address",
    "your-gmail-app-password",
    "change-me",
    "replace-me",
)


def is_gmail_configured(settings: Settings | None = None) -> bool:
    config = settings or get_settings()
    sender = config.gmail_sender_email.strip()
    password = config.gmail_app_password.strip()
    if not sender or not password:
        return False

    lowered = f"{sender} {password}".lower()
    if any(marker in lowered for marker in _PLACEHOLDER_MARKERS):
        return False

    return "@" in sender


def build_email_message(
    *,
    sender_email: str,
    sender_name: str,
    to: list[str],
    subject: str,
    text_body: str,
    html_body: str | None = None,
    reply_to: str | None = None,
) -> EmailMessage:
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = f"{sender_name} <{sender_email}>"
    message["To"] = ", ".join(to)
    if reply_to:
        message["Reply-To"] = reply_to

    message.set_content(text_body)
    if html_body:
        message.add_alternative(html_body, subtype="html")

    return message


def send_via_gmail_smtp(
    *,
    to: list[str],
    subject: str,
    text_body: str,
    html_body: str | None = None,
    reply_to: str | None = None,
    settings: Settings | None = None,
) -> None:
    config = settings or get_settings()

    if not config.enable_email_features:
        raise EmailConfigurationError("Email features are disabled. Set ENABLE_EMAIL_FEATURES=true.")

    if not is_gmail_configured(config):
        raise EmailConfigurationError(
            "Gmail is not configured. Set GMAIL_SENDER_EMAIL and GMAIL_APP_PASSWORD."
        )

    message = build_email_message(
        sender_email=config.gmail_sender_email.strip(),
        sender_name=config.email_from_name.strip() or "Shy Games",
        to=to,
        subject=subject,
        text_body=text_body,
        html_body=html_body,
        reply_to=reply_to,
    )

    try:
        with smtplib.SMTP(config.gmail_smtp_host, config.gmail_smtp_port, timeout=30) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
            smtp.login(
                config.gmail_sender_email.strip(),
                config.gmail_app_password.replace(" ", "").strip(),
            )
            smtp.send_message(message)
    except Exception as exc:  # noqa: BLE001 - surface provider failures cleanly to API layer
        raise EmailDeliveryError(f"Failed to send email through Gmail SMTP: {exc}") from exc
