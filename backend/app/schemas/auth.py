from typing import Literal

from pydantic import BaseModel, Field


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
