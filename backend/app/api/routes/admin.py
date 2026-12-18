from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, UploadFile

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
from app.game_engine.modules.fun_at_school.service import MAX_LEARNING_IMAGE_BYTES
from app.schemas.fun_at_school import FunAtSchoolPackDetail, FunAtSchoolPackSummary
from app.services import documents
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
    topic: Annotated[str, Form(min_length=2, max_length=120)],
    subject: Annotated[str, Form(min_length=1, max_length=80)] = "General Knowledge",
    difficulty: Annotated[str, Form(min_length=1, max_length=20)] = "medium",
    question_count: Annotated[int, Form(ge=3, le=12)] = 6,
    multiple_choice_count: Annotated[int, Form(ge=0, le=12)] = 4,
    text_count: Annotated[int, Form(ge=0, le=12)] = 2,
    admin_prompt: Annotated[str, Form(max_length=2000)] = "",
    source_text: Annotated[str, Form()] = "",
    generate_learning_content: Annotated[bool, Form()] = True,
    source_file: UploadFile | None = File(default=None),
    learning_images: list[UploadFile] | None = File(default=None),
    current_user: SessionUser = Depends(require_admin),
) -> FunAtSchoolPackDetail:
    """Create a pack. Multipart form so an optional source file can be attached.

    `source_text` (pasted passage) and `source_file` (txt, md, csv, pdf, docx) are both sent
    to the LLM when provided.
    """
    payload = AdminGeneratePackRequest(
        topic=topic,
        subject=subject,
        difficulty=difficulty,
        question_count=question_count,
        multiple_choice_count=multiple_choice_count,
        text_count=text_count,
        admin_prompt=admin_prompt,
        source_text=source_text,
        generate_learning_content=generate_learning_content,
    )

    file_name: str | None = None
    file_bytes: bytes | None = None
    if source_file is not None and source_file.filename:
        file_name = source_file.filename
        # Read one byte past the limit so oversized uploads are detected without loading them all.
        file_bytes = source_file.file.read(documents.MAX_UPLOAD_BYTES + 1)

    image_uploads: list[tuple[str, bytes]] = []
    for image in learning_images or []:
        if image.filename:
            image_uploads.append((image.filename, image.file.read(MAX_LEARNING_IMAGE_BYTES + 1)))

    return admin_service.generate_fun_at_school_pack(
        current_user,
        payload,
        file_name=file_name,
        file_bytes=file_bytes,
        learning_image_uploads=image_uploads,
    )


@router.put("/fun-at-school/packs/{pack_id}/status", response_model=FunAtSchoolPackSummary)
def set_fun_at_school_pack_status(
    pack_id: str,
    payload: AdminPackStatusRequest,
    current_user: SessionUser = Depends(require_admin),
) -> FunAtSchoolPackSummary:
    """Archive a pack (hidden from players) or set it back to Active."""
    return admin_service.set_pack_status(pack_id, payload)
