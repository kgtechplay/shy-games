from __future__ import annotations

from app.core.config import get_settings
from app.schemas.email import (
    EmailContentKind,
    EmailContentSendRequest,
    EmailSendRequest,
    EmailSendResponse,
    EmailStatusResponse,
)
from app.services.email.client import is_gmail_configured, send_via_gmail_smtp
from app.services.email.templates import list_supported_content_kinds, render_content_template


def get_email_status() -> EmailStatusResponse:
    settings = get_settings()
    sender = settings.gmail_sender_email.strip() or None
    return EmailStatusResponse(
        enabled=settings.enable_email_features,
        configured=is_gmail_configured(settings),
        sender=sender,
        supported_content_kinds=list_supported_content_kinds(),
    )


def send_email(payload: EmailSendRequest) -> EmailSendResponse:
    recipients = [str(address) for address in payload.to]
    send_via_gmail_smtp(
        to=recipients,
        subject=payload.subject,
        text_body=payload.text_body,
        html_body=payload.html_body,
        reply_to=str(payload.reply_to) if payload.reply_to else None,
    )
    return EmailSendResponse(
        content_kind=payload.content_kind,
        recipients=recipients,
    )


def send_content_email(payload: EmailContentSendRequest) -> EmailSendResponse:
    template = render_content_template(payload.content_kind, payload.context)
    return send_email(
        EmailSendRequest(
            to=payload.to,
            subject=template.subject,
            text_body=template.text_body,
            html_body=template.html_body,
            reply_to=payload.reply_to,
            content_kind=payload.content_kind,
        )
    )


def send_message(
    *,
    to: list[str],
    subject: str,
    text_body: str,
    html_body: str | None = None,
    content_kind: EmailContentKind = EmailContentKind.CUSTOM,
) -> EmailSendResponse:
    """Convenience helper for other backend modules to call later."""
    return send_email(
        EmailSendRequest(
            to=to,
            subject=subject,
            text_body=text_body,
            html_body=html_body,
            content_kind=content_kind,
        )
    )
