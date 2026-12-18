from pydantic import BaseModel, EmailStr, Field

from app.schemas.auth import SessionUser
from app.schemas.fun_at_school import FunAtSchoolPackSummary, PackStatus


class AdminUserCreateRequest(BaseModel):
    login_id: str = Field(min_length=3, max_length=40)
    password: str = Field(min_length=4, max_length=80)
    display_name: str = Field(min_length=1, max_length=80)
    age_band: str = Field(default="12-16", min_length=1, max_length=20)
    email: EmailStr | None = None


class AdminUserPasswordUpdateRequest(BaseModel):
    password: str = Field(min_length=4, max_length=80)


class AdminUserView(BaseModel):
    login_id: str
    display_name: str
    age_band: str
    role: str
    active: bool = True
    email: str | None = None
    status: str = "active"


class AdminApprovalResponse(BaseModel):
    user: AdminUserView
    email_status: str
    message: str


class AdminSettingsView(BaseModel):
    admin_response_email: str | None = None
    email_features_enabled: bool
    email_configured: bool
    storage_backend: str
    storage_mode: str


class AdminSettingsUpdateRequest(BaseModel):
    admin_response_email: EmailStr


class AdminDashboardResponse(BaseModel):
    admin: SessionUser
    settings: AdminSettingsView
    users: list[AdminUserView]
    packs: list[FunAtSchoolPackSummary]


class AdminGeneratePackRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=120)
    subject: str = Field(default="General Knowledge", min_length=1, max_length=80)
    difficulty: str = Field(default="medium", min_length=1, max_length=20)
    question_count: int = Field(default=6, ge=3, le=12)
    multiple_choice_count: int = Field(default=4, ge=0, le=12)
    text_count: int = Field(default=2, ge=0, le=12)
    admin_prompt: str = Field(
        default="",
        max_length=2000,
        description="Extra instructions the admin wants the LLM to follow when generating questions.",
    )
    source_text: str = Field(
        default="",
        description="Optional passage the questions must be based on (for example text from a history book).",
    )
    generate_learning_content: bool = Field(
        default=True,
        description="When true, also ask the LLM for a topic write-up that players can open with Learn.",
    )


class AdminPackStatusRequest(BaseModel):
    status: PackStatus
