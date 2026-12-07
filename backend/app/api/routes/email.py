from typing import NoReturn

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.auth import SessionUser
from app.schemas.email import (
    EmailContentSendRequest,
    EmailSendRequest,
    EmailSendResponse,
    EmailStatusResponse,
)
from app.services.auth.service import get_current_user
from app.services.email.client import EmailConfigurationError, EmailDeliveryError
from app.services.email.service import get_email_status, send_content_email, send_email
from app.services.email.templates import EmailTemplateNotReadyError

router = APIRouter()


def _raise_email_http_error(exc: Exception) -> NoReturn:
    if isinstance(exc, EmailConfigurationError):
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    if isinstance(exc, EmailTemplateNotReadyError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if isinstance(exc, EmailDeliveryError):
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    raise exc


@router.get("/status", response_model=EmailStatusResponse)
def email_status(current_user: SessionUser = Depends(get_current_user)) -> EmailStatusResponse:
    return get_email_status()


@router.post("/send", response_model=EmailSendResponse)
def email_send(
    payload: EmailSendRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> EmailSendResponse:
    try:
        return send_email(payload)
    except (EmailConfigurationError, EmailDeliveryError, EmailTemplateNotReadyError) as exc:
        _raise_email_http_error(exc)


@router.post("/send-content", response_model=EmailSendResponse)
def email_send_content(
    payload: EmailContentSendRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> EmailSendResponse:
    try:
        return send_content_email(payload)
    except (EmailConfigurationError, EmailDeliveryError, EmailTemplateNotReadyError) as exc:
        _raise_email_http_error(exc)