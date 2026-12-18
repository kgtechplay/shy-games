from __future__ import annotations

from app.core.config import get_settings
from app.schemas.admin import (
    AdminApprovalResponse,
    AdminDashboardResponse,
    AdminGeneratePackRequest,
    AdminPackStatusRequest,
    AdminSettingsUpdateRequest,
    AdminSettingsView,
    AdminUserCreateRequest,
    AdminUserPasswordUpdateRequest,
    AdminUserView,
)
from app.schemas.auth import MessageResponse, SessionUser
from app.schemas.fun_at_school import FunAtSchoolPackDetail, FunAtSchoolPackSummary
from app.services import documents
from app.services.auth import onboarding
from app.services.auth import service as auth_service
from app.services.email.client import is_gmail_configured
from app.game_engine.modules.fun_at_school import service as fun_school_service


def get_settings_view() -> AdminSettingsView:
    settings = get_settings()
    return AdminSettingsView(
        admin_response_email=auth_service.get_admin_response_email(),
        email_features_enabled=settings.enable_email_features,
        email_configured=is_gmail_configured(settings),
        storage_backend=settings.storage_backend,
        storage_mode=settings.resolved_storage_backend,
    )


def get_dashboard(admin: SessionUser) -> AdminDashboardResponse:
    users = [AdminUserView(**item) for item in auth_service.list_users()]
    packs = fun_school_service.list_packs(include_archived=True)
    return AdminDashboardResponse(
        admin=admin,
        settings=get_settings_view(),
        users=users,
        packs=packs,
    )


def create_user(payload: AdminUserCreateRequest) -> AdminUserView:
    created = auth_service.create_player_user(
        login_id=payload.login_id,
        password=payload.password,
        display_name=payload.display_name,
        age_band=payload.age_band,
        email=str(payload.email) if payload.email else None,
    )
    return AdminUserView(**created)


def approve_user(login_id: str) -> AdminApprovalResponse:
    user, email_status = onboarding.approve_signup(login_id)
    if email_status == "sent":
        message = f"{user['login_id']} was approved and a confirmation email was sent."
    else:
        message = f"{user['login_id']} was approved, but the confirmation email was not sent ({email_status})."
    return AdminApprovalResponse(user=AdminUserView(**user), email_status=email_status, message=message)


def decline_user(login_id: str) -> MessageResponse:
    user = auth_service.decline_user(login_id)
    return MessageResponse(message=f"The sign-up request from {user['login_id']} was declined and removed.")


def update_password(login_id: str, payload: AdminUserPasswordUpdateRequest) -> AdminUserView:
    updated = auth_service.update_user_password(login_id, payload.password)
    return AdminUserView(**updated)


def update_settings(payload: AdminSettingsUpdateRequest) -> AdminSettingsView:
    auth_service.set_admin_response_email(str(payload.admin_response_email))
    return get_settings_view()


def generate_fun_at_school_pack(
    admin: SessionUser,
    payload: AdminGeneratePackRequest,
    *,
    file_name: str | None = None,
    file_bytes: bytes | None = None,
    learning_image_uploads: list[tuple[str, bytes]] | None = None,
) -> FunAtSchoolPackDetail:
    file_text = documents.extract_text_from_upload(file_name or "", file_bytes) if file_bytes is not None else None
    source_material, source_label = documents.build_source_material(
        pasted_text=payload.source_text,
        file_name=file_name,
        file_text=file_text,
    )
    learning_images = (
        fun_school_service.read_learning_images(learning_image_uploads or [])
        if payload.generate_learning_content
        else []
    )
    return fun_school_service.generate_pack_from_admin(
        created_by=admin.login_id,
        topic=payload.topic,
        subject=payload.subject,
        difficulty=payload.difficulty,
        question_count=payload.question_count,
        multiple_choice_count=payload.multiple_choice_count,
        text_count=payload.text_count,
        admin_prompt=payload.admin_prompt,
        source_material=source_material,
        source_label=source_label,
        generate_learning_content=payload.generate_learning_content,
        learning_images=learning_images,
    )


def set_pack_status(pack_id: str, payload: AdminPackStatusRequest) -> FunAtSchoolPackSummary:
    return fun_school_service.set_pack_status(pack_id, payload.status)
