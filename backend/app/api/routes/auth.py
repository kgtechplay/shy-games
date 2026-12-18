from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.auth import (
    ChangePasswordRequest,
    DeleteAccountRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LoginResponse,
    MessageResponse,
    SessionUser,
    SignupRequest,
    SignupResponse,
)
from app.services.auth import onboarding
from app.services.auth.service import (
    authenticate_user,
    change_own_password,
    create_session,
    delete_account,
    get_admin_response_email,
    get_current_user,
)

router = APIRouter()


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    user = authenticate_user(payload.login_id, payload.password)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    return create_session(user)


@router.post("/signup", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
def signup(payload: SignupRequest) -> SignupResponse:
    return onboarding.submit_signup(payload)


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(payload: ForgotPasswordRequest) -> MessageResponse:
    return onboarding.request_password_reset(payload.identifier)


@router.get("/support")
def support_contact() -> dict[str, str | None]:
    return {"support_email": get_admin_response_email()}


@router.post("/delete-account", response_model=MessageResponse)
def remove_account(payload: DeleteAccountRequest) -> MessageResponse:
    delete_account(payload.login_id, payload.password)
    return MessageResponse(
        message="This account has been deleted, including the username, email, password, and sign-in sessions."
    )


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    current_user: SessionUser = Depends(get_current_user),
) -> MessageResponse:
    change_own_password(current_user.login_id, payload.current_password, payload.new_password)
    return MessageResponse(message="Your password was changed.")
