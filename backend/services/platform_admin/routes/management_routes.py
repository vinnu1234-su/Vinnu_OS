from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from services.platform_admin.controllers import employee_controller
from services.platform_admin.dependencies.authorization import require_permission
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

router = APIRouter(prefix="/platform-admin", tags=["Platform Admin Management"])


@router.get("/employees", response_model=EmployeeListResponse)
def list_employees_route(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    _principal: dict = Depends(require_permission("platform.users.read")),
) -> EmployeeListResponse:
    return employee_controller.list_employees(offset, limit)


@router.post(
    "/employees",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_employee_route(
    payload: EmployeeCreateRequest,
    _principal: dict = Depends(require_permission("platform.users.create")),
) -> EmployeeResponse:
    return employee_controller.create_employee(payload)


@router.get("/employees/{user_id}", response_model=EmployeeResponse)
def get_employee_route(
    user_id: UUID,
    _principal: dict = Depends(require_permission("platform.users.read")),
) -> EmployeeResponse:
    return employee_controller.get_employee(str(user_id))


@router.patch("/employees/{user_id}", response_model=EmployeeResponse)
def update_employee_route(
    user_id: UUID,
    payload: EmployeeUpdateRequest,
    principal: dict = Depends(require_permission("platform.users.update")),
) -> EmployeeResponse:
    return employee_controller.update_employee(str(user_id), payload, principal)


@router.put("/employees/{user_id}/roles", response_model=EmployeeResponse)
def replace_employee_roles_route(
    user_id: UUID,
    payload: EmployeeRolesRequest,
    principal: dict = Depends(require_permission("platform.roles.manage")),
) -> EmployeeResponse:
    return employee_controller.replace_employee_roles(str(user_id), payload, principal)


@router.get("/roles", response_model=list[RoleResponse])
def list_roles_route(
    _principal: dict = Depends(require_permission("platform.roles.read")),
) -> list[RoleResponse]:
    return employee_controller.list_roles()


@router.post(
    "/roles",
    response_model=RoleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_role_route(
    payload: RoleCreateRequest,
    _principal: dict = Depends(require_permission("platform.roles.manage")),
) -> RoleResponse:
    return employee_controller.create_role(payload)


@router.put("/roles/{role_id}/permissions", response_model=RoleResponse)
def replace_role_permissions_route(
    role_id: int,
    payload: RolePermissionsRequest,
    _principal: dict = Depends(require_permission("platform.roles.manage")),
) -> RoleResponse:
    return employee_controller.replace_role_permissions(role_id, payload)


@router.patch("/roles/{role_id}/status", response_model=RoleResponse)
def set_role_status_route(
    role_id: int,
    payload: RoleStatusRequest,
    _principal: dict = Depends(require_permission("platform.roles.manage")),
) -> RoleResponse:
    return employee_controller.set_role_active(role_id, payload)


@router.get("/permissions", response_model=list[PermissionResponse])
def list_permissions_route(
    _principal: dict = Depends(require_permission("platform.roles.read")),
) -> list[PermissionResponse]:
    return employee_controller.list_permissions()


@router.post(
    "/permissions",
    response_model=PermissionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_permission_route(
    payload: PermissionCreateRequest,
    _principal: dict = Depends(require_permission("platform.permissions.manage")),
) -> PermissionResponse:
    return employee_controller.create_permission(payload)
