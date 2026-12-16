from fastapi import APIRouter, Depends

from app.schemas.admin import (
    AdminApprovalResponse,
    AdminDashboardResponse,
    AdminGeneratePackRequest,
    AdminSettingsUpdateRequest,
    AdminSettingsView,
    AdminUserCreateRequest,
    AdminUserPasswordUpdateRequest,
    AdminUserView,
)
from app.schemas.auth import MessageResponse, SessionUser
from app.schemas.fun_at_school import FunAtSchoolPackDetail
from app.services.admin import service as admin_service
from app.services.auth.service import require_admin

router = APIRouter()


@router.get("/dashboard", response_model=AdminDashboardResponse)
def admin_dashboard(current_user: SessionUser = Depends(require_admin)) -> AdminDashboardResponse:
    return admin_service.get_dashboard(current_user)


@router.get("/settings", response_model=AdminSettingsView)
def admin_settings(current_user: SessionUser = Depends(require_admin)) -> AdminSettingsView:
    return admin_service.get_settings_view()


@router.put("/settings", response_model=AdminSettingsView)
def update_admin_settings(
    payload: AdminSettingsUpdateRequest,
    current_user: SessionUser = Depends(require_admin),
) -> AdminSettingsView:
    return admin_service.update_settings(payload)


@router.get("/users", response_model=list[AdminUserView])
def list_users(current_user: SessionUser = Depends(require_admin)) -> list[AdminUserView]:
    return admin_service.get_dashboard(current_user).users


@router.post("/users", response_model=AdminUserView)
def create_user(
    payload: AdminUserCreateRequest,
    current_user: SessionUser = Depends(require_admin),
) -> AdminUserView:
    return admin_service.create_user(payload)


@router.put("/users/{login_id}/password", response_model=AdminUserView)
def update_user_password(
    login_id: str,
    payload: AdminUserPasswordUpdateRequest,
    current_user: SessionUser = Depends(require_admin),
) -> AdminUserView:
    return admin_service.update_password(login_id, payload)


@router.post("/users/{login_id}/approve", response_model=AdminApprovalResponse)
def approve_user(
    login_id: str,
    current_user: SessionUser = Depends(require_admin),
) -> AdminApprovalResponse:
    return admin_service.approve_user(login_id)


@router.post("/users/{login_id}/decline", response_model=MessageResponse)
def decline_user(
    login_id: str,
    current_user: SessionUser = Depends(require_admin),
) -> MessageResponse:
    return admin_service.decline_user(login_id)


@router.post("/fun-at-school/generate", response_model=FunAtSchoolPackDetail)
def generate_fun_at_school_pack(
    payload: AdminGeneratePackRequest,
    current_user: SessionUser = Depends(require_admin),
) -> FunAtSchoolPackDetail:
    return admin_service.generate_fun_at_school_pack(current_user, payload)
