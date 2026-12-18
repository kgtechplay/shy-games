from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    login_id: str = Field(min_length=1)
    password: str = Field(min_length=1)


class SessionUser(BaseModel):
    login_id: str
    display_name: str
    age_band: str
    role: Literal["player", "admin"] = "player"


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: SessionUser


class SignupRequest(BaseModel):
    login_id: str = Field(
        min_length=3,
        max_length=40,
        pattern=r"^[A-Za-z0-9_.-]+$",
        description="Unique username. Letters, numbers, dot, dash, and underscore only.",
    )
    password: str = Field(min_length=6, max_length=80)
    email: EmailStr


class SignupResponse(BaseModel):
    message: str
    status: str = "draft"


class MessageResponse(BaseModel):
    message: str


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=80)
    new_password: str = Field(min_length=6, max_length=80)


class ForgotPasswordRequest(BaseModel):
    identifier: str = Field(
        min_length=3,
        max_length=254,
        description="Username or registered email address.",
    )


class DeleteAccountRequest(BaseModel):
    login_id: str = Field(min_length=1, max_length=40)
    password: str = Field(min_length=1, max_length=80)
