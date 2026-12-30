from __future__ import annotations

import pyodbc
from fastapi import HTTPException, status

from services.platform_admin.models.auth_models import (
    EmployeeCreateRequest,
    EmployeeListResponse,
    EmployeeResponse,
    EmployeeRolesRequest,
    EmployeeUpdateRequest,
    PermissionCreateRequest,
    PermissionResponse,
    RoleCreateRequest,
    RolePermissionsRequest,
    RoleResponse,
    RoleStatusRequest,
)
from services.platform_admin.repositories import auth_repository
from services.platform_admin.security.passwords import hash_password


def _database_unavailable(exc: Exception) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="Platform identity database is unavailable",
    )


def list_employees(offset: int, limit: int) -> EmployeeListResponse:
    try:
        employees = auth_repository.list_employees(offset=offset, limit=limit)
    except (pyodbc.Error, ValueError) as exc:
        raise _database_unavailable(exc)
    return EmployeeListResponse(items=employees, offset=offset, limit=limit)


def get_employee(user_id: str) -> EmployeeResponse:
    try:
        employee = auth_repository.get_employee(user_id)
    except (pyodbc.Error, ValueError) as exc:
        raise _database_unavailable(exc)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return EmployeeResponse(**employee)


def create_employee(payload: EmployeeCreateRequest) -> EmployeeResponse:
    try:
        user_id = auth_repository.create_employee(
            full_name=payload.full_name,
            email=payload.email,
            phone_number=payload.phone_number,
            password_hash=hash_password(payload.initial_password),
            role_names=payload.role_names,
        )
        employee = auth_repository.get_employee(user_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except pyodbc.IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail="Email or phone number is already assigned to a user",
        ) from exc
    except pyodbc.Error as exc:
        raise _database_unavailable(exc)
    if employee is None:
        raise HTTPException(status_code=500, detail="Employee was created but could not be read")
    return EmployeeResponse(**employee)


def update_employee(
    user_id: str, payload: EmployeeUpdateRequest, actor: dict
) -> EmployeeResponse:
    if actor["user_id"] == user_id and payload.is_active is False:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account")
    try:
        existing = auth_repository.get_employee(user_id)
        if existing is None:
            raise HTTPException(status_code=404, detail="Employee not found")
        changes = payload.model_dump(exclude_unset=True)
        changes = {
            key: value
            for key, value in changes.items()
            if value is not None or key in {"email", "phone_number"}
        }
        if not changes:
            raise HTTPException(status_code=422, detail="Provide a non-empty change")
        final_email = changes.get("email", existing["email"])
        final_phone = changes.get("phone_number", existing["phone_number"])
        if not final_email and not final_phone:
            raise HTTPException(
                status_code=422,
                detail="An employee must keep an email address, a phone number, or both",
            )
        auth_repository.update_employee(user_id, changes)
        updated = auth_repository.get_employee(user_id)
    except HTTPException:
        raise
    except pyodbc.IntegrityError as exc:
        raise HTTPException(
            status_code=409,
            detail="Email or phone number is already assigned to a user",
        ) from exc
    except pyodbc.Error as exc:
        raise _database_unavailable(exc)
    if updated is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return EmployeeResponse(**updated)


def replace_employee_roles(
    user_id: str, payload: EmployeeRolesRequest, actor: dict
) -> EmployeeResponse:
    if actor["user_id"] == user_id and not any(
        name.casefold() == "platform admin" for name in payload.role_names
    ):
        raise HTTPException(
            status_code=400,
            detail="You cannot remove your own Platform Admin role",
        )
    try:
        updated = auth_repository.replace_employee_roles(user_id, payload.role_names)
        if not updated:
            raise HTTPException(status_code=404, detail="Employee not found")
        employee = auth_repository.get_employee(user_id)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except pyodbc.Error as exc:
        raise _database_unavailable(exc)
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    return EmployeeResponse(**employee)


def list_roles() -> list[RoleResponse]:
    try:
        roles = auth_repository.list_roles()
    except (pyodbc.Error, ValueError) as exc:
        raise _database_unavailable(exc)
    return [RoleResponse(**role) for role in roles]


def create_role(payload: RoleCreateRequest) -> RoleResponse:
    try:
        role_id = auth_repository.create_role(
            role_name=payload.role_name,
            description=payload.description,
            permission_codes=payload.permission_codes,
        )
        role = next(role for role in auth_repository.list_roles() if role["role_id"] == role_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except pyodbc.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Role name already exists") from exc
    except pyodbc.Error as exc:
        raise _database_unavailable(exc)
    return RoleResponse(**role)


def replace_role_permissions(
    role_id: int, payload: RolePermissionsRequest
) -> RoleResponse:
    try:
        updated = auth_repository.replace_role_permissions(role_id, payload.permission_codes)
        if not updated:
            raise HTTPException(status_code=404, detail="Role not found")
        role = next(role for role in auth_repository.list_roles() if role["role_id"] == role_id)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except pyodbc.Error as exc:
        raise _database_unavailable(exc)
    return RoleResponse(**role)


def set_role_active(role_id: int, payload: RoleStatusRequest) -> RoleResponse:
    try:
        updated = auth_repository.set_role_active(role_id, payload.is_active)
        if not updated:
            raise HTTPException(status_code=404, detail="Role not found")
        role = next(role for role in auth_repository.list_roles() if role["role_id"] == role_id)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except pyodbc.Error as exc:
        raise _database_unavailable(exc)
    return RoleResponse(**role)


def list_permissions() -> list[PermissionResponse]:
    try:
        permissions = auth_repository.list_permissions()
    except (pyodbc.Error, ValueError) as exc:
        raise _database_unavailable(exc)
    return [PermissionResponse(**permission) for permission in permissions]


def create_permission(payload: PermissionCreateRequest) -> PermissionResponse:
    try:
        permission_id = auth_repository.create_permission(
            permission_code=payload.permission_code,
            description=payload.description,
        )
        permission = next(
            permission
            for permission in auth_repository.list_permissions()
            if permission["permission_id"] == permission_id
        )
    except pyodbc.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="Permission code already exists") from exc
    except pyodbc.Error as exc:
        raise _database_unavailable(exc)
    return PermissionResponse(**permission)
