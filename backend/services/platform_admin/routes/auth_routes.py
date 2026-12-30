from fastapi import APIRouter, Depends, Request, status

from services.platform_admin.controllers.auth_controller import (
    change_password,
    complete_password_reset,
    current_user,
    login,
    logout,
    request_password_reset,
)
from services.platform_admin.dependencies.authorization import (
    get_current_principal,
    require_permission,
)
from services.platform_admin.models.auth_models import (
    ChangePasswordRequest,
    CurrentUserResponse,
    LoginRequest,
    LoginResponse,
    MessageResponse,
    PasswordResetCompleteRequest,
    PasswordResetOtpRequest,
)

router = APIRouter(prefix="/platform-admin", tags=["Platform Admin"])


@router.post("/auth/login", response_model=LoginResponse)
def login_route(payload: LoginRequest, request: Request) -> LoginResponse:
    return login(payload, request)


@router.get("/auth/me", response_model=CurrentUserResponse)
def me_route(
    principal: dict = Depends(get_current_principal),
) -> CurrentUserResponse:
    return current_user(principal)


@router.post("/auth/logout", response_model=MessageResponse)
def logout_route(
    principal: dict = Depends(get_current_principal),
) -> MessageResponse:
    return logout(principal)


@router.post("/auth/change-password", response_model=MessageResponse)
def change_password_route(
    payload: ChangePasswordRequest,
    principal: dict = Depends(get_current_principal),
) -> MessageResponse:
    return change_password(payload, principal)


@router.post(
    "/auth/forgot-password/request-otp",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def request_password_reset_route(
    payload: PasswordResetOtpRequest, request: Request
) -> MessageResponse:
    return request_password_reset(payload, request)


@router.post("/auth/forgot-password/reset", response_model=MessageResponse)
def complete_password_reset_route(
    payload: PasswordResetCompleteRequest,
) -> MessageResponse:
    return complete_password_reset(payload)


@router.get(
    "/access-check",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(require_permission("platform.dashboard.read"))],
)
def access_check_route() -> dict[str, str]:
    return {"status": "authorized", "scope": "platform-admin"}
