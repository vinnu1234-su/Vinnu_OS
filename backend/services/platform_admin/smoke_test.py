"""Smoke-test the Platform Admin HTTP API with isolated test records.

Run from this service folder while its Uvicorn server is running. Credentials
are prompted at runtime and the password/access token are never printed. A
successful run leaves uniquely named test role/permission records and an
inactive employee; remove them by manually running the SQL cleanup file.
"""

from __future__ import annotations

import json
import os
import sys
from getpass import getpass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import uuid4

BASE_URL = os.getenv("VINNUOS_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def request_api(
    method: str,
    path: str,
    *,
    body: dict | None = None,
    token: str | None = None,
) -> tuple[int, dict | list | None]:
    headers: dict[str, str] = {}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = Request(f"{BASE_URL}{path}", data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=10) as response:
            content = response.read()
            return response.status, json.loads(content) if content else None
    except HTTPError as error:
        content = error.read()
        try:
            result = json.loads(content) if content else None
        except json.JSONDecodeError:
            result = None
        return error.code, result
    except URLError as error:
        raise RuntimeError(f"Cannot reach {BASE_URL}: {error.reason}") from error


def check(name: str, method: str, path: str, expected: int, **kwargs):
    status_code, body = request_api(method, path, **kwargs)
    passed = status_code == expected
    print(f"{'PASS' if passed else 'FAIL'} {name}: HTTP {status_code} (expected {expected})")
    if not passed and isinstance(body, dict) and body.get("detail"):
        print(f"     detail: {body['detail']}")
    return passed, body


def main() -> int:
    total = 0
    failures = 0

    def run_check(name: str, method: str, path: str, expected: int, **kwargs):
        nonlocal total, failures
        total += 1
        passed, body = check(name, method, path, expected, **kwargs)
        if not passed:
            failures += 1
        return body

    run_check("health", "GET", "/api/health", 200)

    identifier = input("Platform admin email or phone: ").strip()
    password = getpass("Platform admin password: ")
    login_body = run_check(
        "login",
        "POST",
        "/api/v1/platform-admin/auth/login",
        200,
        body={"email_or_phone": identifier, "password": password},
    )
    if not isinstance(login_body, dict) or not login_body.get("access_token"):
        print("Stopped: login did not return an access token.")
        return 1

    token = login_body["access_token"]
    if login_body.get("must_change_password"):
        print("This account requires its first password change.")
        while True:
            new_password = getpass("Choose a new password (at least 12 characters): ")
            confirmation = getpass("Confirm new password: ")
            if new_password != confirmation:
                print("Passwords did not match. Try again.")
            elif len(new_password) < 12:
                print("Password must be at least 12 characters. Try again.")
            elif new_password == password:
                print("Choose a different password. Try again.")
            else:
                break
        change_body = {
            "current_password": password,
            "new_password": new_password,
        }
        result = run_check(
            "first password change",
            "POST",
            "/api/v1/platform-admin/auth/change-password",
            200,
            body=change_body,
            token=token,
        )
        if not isinstance(result, dict) or result.get("message") != "Password changed":
            print("Stopped: first password change failed.")
            return 1
        password = new_password

    me = run_check(
        "current user", "GET", "/api/v1/platform-admin/auth/me", 200, token=token
    )
    if not isinstance(me, dict) or not isinstance(me.get("user"), dict):
        print("Stopped: the bearer token could not access the current-user endpoint.")
        return 1

    run_check("access check", "GET", "/api/v1/platform-admin/access-check", 200, token=token)
    run_check(
        "employee list",
        "GET",
        "/api/v1/platform-admin/employees?offset=0&limit=10",
        200,
        token=token,
    )

    user = me["user"]
    user_id = user["user_id"]
    duplicate_contact = user.get("email") or user.get("phone_number")
    if not duplicate_contact:
        print("Stopped: the signed-in account has no email or phone for the duplicate check.")
        return 1
    run_check(
        "employee detail",
        "GET",
        f"/api/v1/platform-admin/employees/{user_id}",
        200,
        token=token,
    )

    roles = run_check("role list", "GET", "/api/v1/platform-admin/roles", 200, token=token)
    permissions = run_check(
        "permission list", "GET", "/api/v1/platform-admin/permissions", 200, token=token
    )
    if not isinstance(roles, list) or not isinstance(permissions, list):
        print("Stopped: role or permission seed data is missing.")
        return 1

    system_role = next(
        (role for role in roles if role.get("role_name") == "PlatformSuperAdmin"), None
    )
    if system_role is None:
        print("Stopped: PlatformSuperAdmin role is missing; rerun the seed SQL in SSMS.")
        return 1
    if not any(p.get("permission_code") == "platform.dashboard.read" for p in permissions):
        print("Stopped: seeded permissions are missing; rerun the seed SQL in SSMS.")
        return 1
    if "platform.permissions.manage" not in me.get("permissions", []):
        role_has_permission = (
            "platform.permissions.manage" in system_role.get("permission_codes", [])
        )
        if not role_has_permission:
            reason = "The PlatformSuperAdmin role has no platform.permissions.manage mapping."
        elif "PlatformSuperAdmin" not in me.get("roles", []):
            reason = "The signed-in user is not assigned the PlatformSuperAdmin role."
        else:
            reason = "The current user permissions do not reflect the role mapping."
        print(
            f"Preflight failed: {reason}\n"
            "Check SQL_SERVER and SQL_DATABASE in backend/.env against the SSMS "
            "connection, then run backend/sql/03_grant_platform_permissions_manage.sql "
            "in that same database and rerun this test. No test data was created."
        )
        run_check(
            "logout after failed preflight",
            "POST",
            "/api/v1/platform-admin/auth/logout",
            200,
            token=token,
            body={},
        )
        return 1

    marker = uuid4().hex[:12]
    test_role_name = f"SmokeTestRole_{marker}"
    test_permission_code = f"smoketest.{marker}"
    test_email = f"smoke.{marker}@example.invalid"

    created_permission = run_check(
        "create test permission",
        "POST",
        "/api/v1/platform-admin/permissions",
        201,
        token=token,
        body={
            "permission_code": test_permission_code,
            "description": "Temporary permission created by the API smoke test",
        },
    )
    if not isinstance(created_permission, dict) or not created_permission.get("permission_id"):
        run_check("logout", "POST", "/api/v1/platform-admin/auth/logout", 200, token=token, body={})
        return 1

    created_role = run_check(
        "create test role",
        "POST",
        "/api/v1/platform-admin/roles",
        201,
        token=token,
        body={
            "role_name": test_role_name,
            "description": "Temporary role created by the API smoke test",
            "permission_codes": [test_permission_code],
        },
    )
    if not isinstance(created_role, dict) or not created_role.get("role_id"):
        run_check("logout", "POST", "/api/v1/platform-admin/auth/logout", 200, token=token, body={})
        return 1

    created_employee = run_check(
        "create test employee",
        "POST",
        "/api/v1/platform-admin/employees",
        201,
        token=token,
        body={
            "full_name": f"Smoke Test {marker}",
            "email": test_email,
            "phone_number": None,
            "initial_password": f"Smoke-Test-{marker}-Pass!",
            "role_names": [test_role_name],
        },
    )
    if not isinstance(created_employee, dict) or not created_employee.get("user_id"):
        run_check("logout", "POST", "/api/v1/platform-admin/auth/logout", 200, token=token, body={})
        return 1

    test_employee_id = created_employee["user_id"]
    run_check(
        "get created test employee",
        "GET",
        f"/api/v1/platform-admin/employees/{test_employee_id}",
        200,
        token=token,
    )
    run_check(
        "update test employee",
        "PATCH",
        f"/api/v1/platform-admin/employees/{test_employee_id}",
        200,
        token=token,
        body={"full_name": f"Smoke Test Updated {marker}"},
    )
    run_check(
        "replace test employee roles",
        "PUT",
        f"/api/v1/platform-admin/employees/{test_employee_id}/roles",
        200,
        token=token,
        body={"role_names": [test_role_name]},
    )
    run_check(
        "clear test role permissions",
        "PUT",
        f"/api/v1/platform-admin/roles/{created_role['role_id']}/permissions",
        200,
        token=token,
        body={"permission_codes": []},
    )
    run_check(
        "assign test role permission",
        "PUT",
        f"/api/v1/platform-admin/roles/{created_role['role_id']}/permissions",
        200,
        token=token,
        body={"permission_codes": [test_permission_code]},
    )
    run_check(
        "deactivate test employee",
        "PATCH",
        f"/api/v1/platform-admin/employees/{test_employee_id}",
        200,
        token=token,
        body={"is_active": False},
    )

    run_check(
        "duplicate employee rejected",
        "POST",
        "/api/v1/platform-admin/employees",
        409,
        token=token,
        body={
            "full_name": "Smoke test duplicate (not inserted)",
            "email": duplicate_contact if user.get("email") else None,
            "phone_number": duplicate_contact if not user.get("email") else None,
            "initial_password": "Smoke-Only-Password-123!",
            "role_names": ["PlatformSuperAdmin"],
        },
    )
    run_check(
        "nonexistent employee update",
        "PATCH",
        "/api/v1/platform-admin/employees/00000000-0000-0000-0000-000000000000",
        404,
        token=token,
        body={"is_active": False},
    )
    run_check(
        "nonexistent employee role assignment",
        "PUT",
        "/api/v1/platform-admin/employees/00000000-0000-0000-0000-000000000000/roles",
        404,
        token=token,
        body={"role_names": ["PlatformSuperAdmin"]},
    )
    run_check(
        "duplicate role rejected",
        "POST",
        "/api/v1/platform-admin/roles",
        409,
        token=token,
        body={"role_name": "PlatformSuperAdmin", "permission_codes": []},
    )
    run_check(
        "system role permission replacement blocked",
        "PUT",
        f"/api/v1/platform-admin/roles/{system_role['role_id']}/permissions",
        422,
        token=token,
        body={"permission_codes": []},
    )
    run_check(
        "duplicate permission rejected",
        "POST",
        "/api/v1/platform-admin/permissions",
        409,
        token=token,
        body={
            "permission_code": "platform.dashboard.read",
            "description": "Smoke test duplicate (not inserted)",
        },
    )

    run_check(
        "incorrect current password rejected",
        "POST",
        "/api/v1/platform-admin/auth/change-password",
        400,
        token=token,
        body={
            "current_password": "not-the-current-password-!",
            "new_password": "Smoke-Only-Password-456!",
        },
    )
    run_check("logout", "POST", "/api/v1/platform-admin/auth/logout", 200, token=token, body={})
    run_check(
        "revoked token rejected",
        "GET",
        "/api/v1/platform-admin/auth/me",
        401,
        token=token,
    )

    print(f"Smoke test summary: {total - failures}/{total} checks passed.")
    print(f"Test employee {test_email} was deactivated after checks.")
    print(f"Test role {test_role_name} and permission {test_permission_code} remain in the database.")
    print("To remove these test records, manually run backend/sql/04_cleanup_smoke_test_data.sql in SSMS.")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (RuntimeError, KeyboardInterrupt) as error:
        print(f"Smoke test stopped: {error}", file=sys.stderr)
        raise SystemExit(1)
