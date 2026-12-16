from enum import Enum

from pydantic import BaseModel, EmailStr, Field


class EmailContentKind(str, Enum):
    """Named message types games or admin flows can request later."""

    CUSTOM = "custom"
    WELCOME = "welcome"
    CREDENTIALS = "credentials"
    GAME_SUMMARY = "game_summary"
    ADMIN_ALERT = "admin_alert"
    ACCOUNT_APPROVED = "account_approved"
    PASSWORD_RESET = "password_reset"


class EmailSendRequest(BaseModel):
    to: list[EmailStr] = Field(min_length=1)
    subject: str = Field(min_length=1, max_length=200)
    text_body: str = Field(min_length=1)
    html_body: str | None = None
    reply_to: EmailStr | None = None
    content_kind: EmailContentKind = EmailContentKind.CUSTOM


class EmailContentSendRequest(BaseModel):
    """Send a named content template once templates are filled in."""

    to: list[EmailStr] = Field(min_length=1)
    content_kind: EmailContentKind
    context: dict[str, str] = Field(default_factory=dict)
    reply_to: EmailStr | None = None


class EmailSendResponse(BaseModel):
    status: str = "sent"
    provider: str = "gmail_smtp"
    content_kind: EmailContentKind
    recipients: list[str]


class EmailStatusResponse(BaseModel):
    enabled: bool
    configured: bool
    provider: str = "gmail_smtp"
    sender: str | None = None
    supported_content_kinds: list[EmailContentKind]
