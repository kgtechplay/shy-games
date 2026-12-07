from __future__ import annotations

from app.core.config import get_settings
from app.schemas.admin import (
    AdminDashboardResponse,
    AdminGeneratePackRequest,
    AdminSettingsUpdateRequest,
    AdminSettingsView,
    AdminUserCreateRequest,
    AdminUserPasswordUpdateRequest,
    AdminUserView,
)
from app.schemas.auth import SessionUser
from app.schemas.fun_at_school import FunAtSchoolPackDetail
from app.services.auth import service as auth_service
from app.services.email.client import is_gmail_configured
from app.game_engine.modules.fun_at_school import service as fun_school_service


def get_settings_view() -> AdminSettingsView:
    settings = get_settings()
    return AdminSettingsView(
        admin_response_email=auth_service.get_admin_response_email(),
        email_features_enabled=settings.enable_email_features,
        email_configured=is_gmail_configured(settings),
    )


def get_dashboard(admin: SessionUser) -> AdminDashboardResponse:
    users = [AdminUserView(**item) for item in auth_service.list_users()]
    packs = fun_school_service.list_packs(include_unpublished=True)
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
    )
    return AdminUserView(**created)


def update_password(login_id: str, payload: AdminUserPasswordUpdateRequest) -> AdminUserView:
    updated = auth_service.update_user_password(login_id, payload.password)
    return AdminUserView(**updated)


def update_settings(payload: AdminSettingsUpdateRequest) -> AdminSettingsView:
    auth_service.set_admin_response_email(str(payload.admin_response_email))
    return get_settings_view()


def generate_fun_at_school_pack(
    admin: SessionUser,
    payload: AdminGeneratePackRequest,
) -> FunAtSchoolPackDetail:
    return fun_school_service.generate_pack_from_admin(
        created_by=admin.login_id,
        topic=payload.topic,
        subject=payload.subject,
        difficulty=payload.difficulty,
        question_count=payload.question_count,
        multiple_choice_count=payload.multiple_choice_count,
        text_count=payload.text_count,
        admin_prompt=payload.admin_prompt,
        publish=payload.publish,
    )
