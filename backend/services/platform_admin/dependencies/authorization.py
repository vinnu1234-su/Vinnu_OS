from __future__ import annotations

import pyodbc
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from uuid import UUID

from services.platform_admin.repositories.auth_repository import get_active_session
from services.platform_admin.security.tokens import (
    TokenConfigurationError,
    decode_access_token,
    hash_access_token,
)

_bearer = HTTPBearer(auto_error=False)


def get_current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
) -> dict:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer access token required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        claims = decode_access_token(credentials.credentials)
        if claims is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired access token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        principal = get_active_session(hash_access_token(credentials.credentials))
    except (pyodbc.Error, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Platform identity database is unavailable",
        ) from exc
    except TokenConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JWT signing key is not configured",
        ) from exc
    if principal is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session is invalid, expired, or closed",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        session_matches = UUID(claims["sid"]) == UUID(principal["session_id"])
        user_matches = UUID(claims["sub"]) == UUID(principal["user_id"])
    except (ValueError, TypeError):
        session_matches = False
        user_matches = False
    if not session_matches or not user_matches:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token does not match its database session",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return principal


def require_permission(permission_code: str):
    def dependency(principal: dict = Depends(get_current_principal)) -> dict:
        if principal["must_change_password"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Change the initial password before using platform admin features",
            )
        if permission_code not in principal["permissions"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to perform this action",
            )
        return principal

    return dependency
