from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pyodbc
from fastapi import HTTPException, Request, status

from services.platform_admin.models.auth_models import (
    ChangePasswordRequest,
    CurrentUserResponse,
    LoginRequest,
    LoginResponse,
    MessageResponse,
    PasswordResetCompleteRequest,
    PasswordResetOtpRequest,
    UserSummary,
)
from services.platform_admin.repositories import auth_repository
from services.platform_admin.security.passwords import hash_password, verify_password
from services.platform_admin.security.email_sender import (
    EmailConfigurationError,
    get_smtp_settings,
    send_password_reset_otp,
)
from services.platform_admin.security.tokens import (
    TokenConfigurationError,
    _signing_key,
    create_access_token,
    hash_access_token,
)

SESSION_LIFETIME = timedelta(hours=12)
RESET_REQUEST_MESSAGE = "If the account exists, a password reset code will be sent to its registered email."
_logger = logging.getLogger(__name__)


def _password_reset_code_hash(user_id: str, otp: str) -> str:
    key = _signing_key().encode("utf-8")
    value = f"{user_id}:{otp}".encode("utf-8")
    return hmac.new(key, value, hashlib.sha256).hexdigest()


def login(payload: LoginRequest, request: Request) -> LoginResponse:
    try:
        user = auth_repository.get_user_for_login(payload.email_or_phone)
        if user is None or not verify_password(payload.password, user["password_hash"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email/phone number or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user["is_active"]:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email/phone number or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        roles, permissions = auth_repository.get_roles_and_permissions(user["user_id"])
        if not roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No active platform role is assigned to this account",
            )

        session_id = str(uuid4())
        expires_at = datetime.now(timezone.utc) + SESSION_LIFETIME
        token = create_access_token(
            user_id=user["user_id"],
            session_id=session_id,
            expires_at=expires_at,
        )
        client_ip = request.client.host if request.client else None
        auth_repository.create_user_session(
            session_id=session_id,
            user_id=user["user_id"],
            token_hash=hash_access_token(token),
            expires_at_utc=expires_at.replace(tzinfo=None),
            user_agent=request.headers.get("user-agent"),
            client_ip=client_ip,
        )
    except HTTPException:
        raise
    except TokenConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT signing key is not configured",
        ) from exc
    except (pyodbc.Error, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Platform identity database is unavailable",
        ) from exc

    return LoginResponse(
        access_token=token,
        expires_at=expires_at,
        must_change_password=user["must_change_password"],
        user=UserSummary(
            user_id=user["user_id"],
            full_name=user["full_name"],
            email=user["email"],
            phone_number=user["phone_number"],
        ),
        roles=roles,
        permissions=permissions,
    )


def current_user(principal: dict) -> CurrentUserResponse:
    return CurrentUserResponse(
        user=UserSummary(
            user_id=principal["user_id"],
            full_name=principal["full_name"],
            email=principal["email"],
            phone_number=principal["phone_number"],
        ),
        roles=principal["roles"],
        permissions=principal["permissions"],
        must_change_password=principal["must_change_password"],
    )


def logout(principal: dict) -> MessageResponse:
    try:
        auth_repository.revoke_session(principal["session_id"], principal["user_id"])
    except (pyodbc.Error, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Platform identity database is unavailable",
        ) from exc
    return MessageResponse(message="Session closed")


def change_password(payload: ChangePasswordRequest, principal: dict) -> MessageResponse:
    try:
        user = auth_repository.get_user_by_id(principal["user_id"])
        if user is None or not verify_password(
            payload.current_password, user["password_hash"]
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect",
            )
        if payload.current_password == payload.new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different from the current password",
            )
        auth_repository.change_user_password(
            user_id=principal["user_id"],
            current_session_id=principal["session_id"],
            password_hash=hash_password(payload.new_password),
        )
    except HTTPException:
        raise
    except (pyodbc.Error, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Platform identity database is unavailable",
        ) from exc
    return MessageResponse(message="Password changed")


def request_password_reset(
    payload: PasswordResetOtpRequest, request: Request
) -> MessageResponse:
    # Check SMTP configuration before looking up the account so this response
    # does not reveal whether an email is registered.
    try:
        get_smtp_settings()
    except EmailConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Email delivery is not configured. Ask the administrator to configure SMTP.",
        ) from exc

    try:
        user = auth_repository.get_active_user_by_email(payload.email)
        if user is None:
            return MessageResponse(message=RESET_REQUEST_MESSAGE)

        otp = f"{secrets.randbelow(1_000_000):06d}"
        reset_id = auth_repository.create_password_reset_challenge(
            user_id=user["user_id"],
            code_hash=_password_reset_code_hash(user["user_id"], otp),
            request_ip=request.client.host if request.client else None,
        )
        if reset_id is None:
            return MessageResponse(message=RESET_REQUEST_MESSAGE)

        try:
            send_password_reset_otp(
                to_email=user["email"], full_name=user["full_name"], otp=otp
            )
        except Exception:
            auth_repository.cancel_password_reset_challenge(reset_id)
            _logger.exception("Password-reset email delivery failed")
        return MessageResponse(message=RESET_REQUEST_MESSAGE)
    except HTTPException:
        raise
    except TokenConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password reset signing configuration is unavailable",
        ) from exc
    except (pyodbc.Error, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Platform identity database is unavailable",
        ) from exc


def complete_password_reset(
    payload: PasswordResetCompleteRequest,
) -> MessageResponse:
    try:
        user = auth_repository.get_active_user_by_email(payload.email)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The reset code is invalid or expired",
            )
        reset_id = auth_repository.verify_password_reset_code(
            user_id=user["user_id"],
            code_hash=_password_reset_code_hash(user["user_id"], payload.otp),
        )
        if reset_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The reset code is invalid or expired",
            )
        updated = auth_repository.complete_password_reset(
            reset_id=reset_id,
            user_id=user["user_id"],
            password_hash=hash_password(payload.new_password),
        )
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="The reset code is invalid or expired",
            )
    except HTTPException:
        raise
    except TokenConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password reset signing configuration is unavailable",
        ) from exc
    except (pyodbc.Error, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Platform identity database is unavailable",
        ) from exc
    return MessageResponse(message="Password changed. Sign in with your new password.")
