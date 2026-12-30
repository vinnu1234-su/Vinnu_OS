from __future__ import annotations

import hmac
import re
from contextlib import closing
from datetime import datetime
from typing import Any

import pyodbc

from database.sql_server import connect_sql_server


def normalize_identifier(identifier: str) -> tuple[str, str]:
    value = identifier.strip()
    if "@" in value:
        return "email", value.casefold()
    digits = re.sub(r"\D", "", value)
    return "phone", digits


def get_user_for_login(identifier: str) -> dict[str, Any] | None:
    kind, normalized = normalize_identifier(identifier)
    if not normalized:
        return None

    sql = (
        "SELECT UserId, FullName, Email, PhoneNumber, PasswordHash, IsActive, "
        "MustChangePassword FROM dbo.Users WHERE Email = ?"
        if kind == "email"
        else "SELECT UserId, FullName, Email, PhoneNumber, PasswordHash, IsActive, "
        "MustChangePassword FROM dbo.Users WHERE PhoneNumber = ?"
    )
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(sql, normalized)
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "user_id": str(row[0]),
        "full_name": row[1],
        "email": row[2],
        "phone_number": row[3],
        "password_hash": row[4],
        "is_active": bool(row[5]),
        "must_change_password": bool(row[6]),
    }


def get_user_by_id(user_id: str) -> dict[str, Any] | None:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "SELECT UserId, FullName, Email, PhoneNumber, PasswordHash, IsActive, "
                "MustChangePassword FROM dbo.Users WHERE UserId = ?",
                user_id,
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {
        "user_id": str(row[0]),
        "full_name": row[1],
        "email": row[2],
        "phone_number": row[3],
        "password_hash": row[4],
        "is_active": bool(row[5]),
        "must_change_password": bool(row[6]),
    }


def get_active_user_by_email(email: str) -> dict[str, str] | None:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "SELECT UserId, FullName, Email FROM dbo.Users "
                "WHERE Email = ? AND IsActive = 1",
                email,
            )
            row = cursor.fetchone()
    if row is None:
        return None
    return {"user_id": str(row[0]), "full_name": row[1], "email": row[2]}


def create_password_reset_challenge(
    *, user_id: str, code_hash: str, request_ip: str | None
) -> str | None:
    """Create an OTP challenge if per-account and per-IP limits allow it."""
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "SELECT COUNT_BIG(1), "
                "COALESCE(SUM(CASE WHEN CreatedAtUtc >= DATEADD(minute, -1, SYSUTCDATETIME()) "
                "THEN 1 ELSE 0 END), 0) "
                "FROM dbo.PasswordResetOtps "
                "WHERE UserId = ? AND CreatedAtUtc >= DATEADD(hour, -1, SYSUTCDATETIME())",
                user_id,
            )
            account_count, account_last_minute = cursor.fetchone()
            if int(account_count) >= 5 or int(account_last_minute) >= 1:
                return None

            if request_ip:
                cursor.execute(
                    "SELECT COUNT_BIG(1) FROM dbo.PasswordResetOtps "
                    "WHERE RequestIp = ? "
                    "AND CreatedAtUtc >= DATEADD(hour, -1, SYSUTCDATETIME())",
                    request_ip,
                )
                if int(cursor.fetchone()[0]) >= 20:
                    return None

            cursor.execute(
                "UPDATE dbo.PasswordResetOtps "
                "SET ConsumedAtUtc = SYSUTCDATETIME() "
                "WHERE UserId = ? AND ConsumedAtUtc IS NULL",
                user_id,
            )
            cursor.execute(
                "INSERT INTO dbo.PasswordResetOtps "
                "(UserId, CodeHash, ExpiresAtUtc, RequestIp) "
                "OUTPUT CONVERT(NVARCHAR(36), INSERTED.ResetId) "
                "VALUES (?, ?, DATEADD(minute, 10, SYSUTCDATETIME()), ?)",
                user_id,
                code_hash,
                request_ip,
            )
            reset_id = str(cursor.fetchone()[0])
        connection.commit()
    return reset_id


def cancel_password_reset_challenge(reset_id: str) -> None:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "UPDATE dbo.PasswordResetOtps SET ConsumedAtUtc = SYSUTCDATETIME() "
                "WHERE ResetId = ? AND ConsumedAtUtc IS NULL",
                reset_id,
            )
        connection.commit()


def verify_password_reset_code(*, user_id: str, code_hash: str) -> str | None:
    """Check and count OTP attempts while serializing use of the challenge row."""
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "SELECT TOP (1) ResetId, CodeHash, ExpiresAtUtc, FailedAttempts "
                "FROM dbo.PasswordResetOtps WITH (UPDLOCK, ROWLOCK) "
                "WHERE UserId = ? AND ConsumedAtUtc IS NULL "
                "ORDER BY CreatedAtUtc DESC",
                user_id,
            )
            row = cursor.fetchone()
            if row is None:
                return None

            reset_id = str(row[0])
            expired = row[2] <= datetime.utcnow()
            attempts = int(row[3])
            if expired or attempts >= 5:
                cursor.execute(
                    "UPDATE dbo.PasswordResetOtps SET ConsumedAtUtc = SYSUTCDATETIME() "
                    "WHERE ResetId = ?",
                    reset_id,
                )
                connection.commit()
                return None

            if not hmac.compare_digest(str(row[1]), code_hash):
                cursor.execute(
                    "UPDATE dbo.PasswordResetOtps "
                    "SET FailedAttempts = FailedAttempts + 1, "
                    "ConsumedAtUtc = CASE WHEN FailedAttempts + 1 >= 5 "
                    "THEN SYSUTCDATETIME() ELSE ConsumedAtUtc END "
                    "WHERE ResetId = ?",
                    reset_id,
                )
                connection.commit()
                return None

            cursor.execute(
                "UPDATE dbo.PasswordResetOtps SET VerifiedAtUtc = SYSUTCDATETIME() "
                "WHERE ResetId = ? AND ConsumedAtUtc IS NULL "
                "AND ExpiresAtUtc > SYSUTCDATETIME() AND FailedAttempts < 5",
                reset_id,
            )
            if cursor.rowcount != 1:
                connection.rollback()
                return None
        connection.commit()
    return reset_id


def complete_password_reset(
    *, reset_id: str, user_id: str, password_hash: str
) -> bool:
    """Consume a verified OTP, update the password, and revoke active sessions."""
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "UPDATE dbo.PasswordResetOtps SET ConsumedAtUtc = SYSUTCDATETIME() "
                "OUTPUT INSERTED.UserId "
                "WHERE ResetId = ? AND UserId = ? AND ConsumedAtUtc IS NULL "
                "AND VerifiedAtUtc >= DATEADD(minute, -5, SYSUTCDATETIME()) "
                "AND ExpiresAtUtc > SYSUTCDATETIME() AND FailedAttempts < 5",
                reset_id,
                user_id,
            )
            reset_row = cursor.fetchone()
            if reset_row is None:
                connection.rollback()
                return False

            cursor.execute(
                "UPDATE dbo.Users SET PasswordHash = ?, MustChangePassword = 0, "
                "UpdatedAtUtc = SYSUTCDATETIME() WHERE UserId = ? AND IsActive = 1",
                password_hash,
                user_id,
            )
            if cursor.rowcount != 1:
                connection.rollback()
                return False
            cursor.execute(
                "UPDATE dbo.UserSessions SET RevokedAtUtc = SYSUTCDATETIME() "
                "WHERE UserId = ? AND RevokedAtUtc IS NULL",
                user_id,
            )
        connection.commit()
    return True


def get_roles_and_permissions(user_id: str) -> tuple[list[str], list[str]]:
    roles: set[str] = set()
    permissions: set[str] = set()
    sql = """
        SELECT r.RoleName, p.PermissionCode
        FROM dbo.UserRoles AS ur
        INNER JOIN dbo.Roles AS r ON r.RoleId = ur.RoleId
        LEFT JOIN dbo.RolePermissions AS rp ON rp.RoleId = r.RoleId
        LEFT JOIN dbo.Permissions AS p ON p.PermissionId = rp.PermissionId
        WHERE ur.UserId = ? AND r.IsActive = 1
          AND (p.PermissionId IS NULL OR p.IsActive = 1)
    """
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(sql, user_id)
            for role_name, permission_code in cursor.fetchall():
                roles.add(role_name)
                if permission_code:
                    permissions.add(permission_code)
    return sorted(roles), sorted(permissions)


def create_user_session(
    *,
    session_id: str,
    user_id: str,
    token_hash: str,
    expires_at_utc: datetime,
    user_agent: str | None,
    client_ip: str | None,
) -> None:
    sql = """
        INSERT INTO dbo.UserSessions
        (
            SessionId, UserId, TokenHash, ExpiresAtUtc, LastUsedAtUtc, UserAgent, ClientIp
        )
        VALUES (?, ?, ?, ?, SYSUTCDATETIME(), ?, ?)
    """
    params = (
        session_id,
        user_id,
        token_hash,
        expires_at_utc,
        user_agent,
        client_ip,
    )
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(sql, params)
            cursor.execute(
                "UPDATE dbo.Users SET LastLoginAtUtc = SYSUTCDATETIME() WHERE UserId = ?",
                user_id,
            )
        connection.commit()


def get_active_session(token_hash: str) -> dict[str, Any] | None:
    sql = """
        SELECT s.SessionId, u.UserId, u.FullName, u.Email, u.PhoneNumber,
               u.MustChangePassword
        FROM dbo.UserSessions AS s
        INNER JOIN dbo.Users AS u ON u.UserId = s.UserId
        WHERE s.TokenHash = ?
          AND s.RevokedAtUtc IS NULL
          AND s.ExpiresAtUtc > SYSUTCDATETIME()
          AND u.IsActive = 1
    """
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(sql, token_hash)
            row = cursor.fetchone()
            if row is None:
                return None
            cursor.execute(
                "UPDATE dbo.UserSessions SET LastUsedAtUtc = SYSUTCDATETIME() "
                "WHERE SessionId = ?",
                str(row[0]),
            )
        connection.commit()
    roles, permissions = get_roles_and_permissions(str(row[1]))
    return {
        "session_id": str(row[0]),
        "user_id": str(row[1]),
        "full_name": row[2],
        "email": row[3],
        "phone_number": row[4],
        "must_change_password": bool(row[5]),
        "roles": roles,
        "permissions": permissions,
    }


def revoke_session(session_id: str, user_id: str) -> None:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "UPDATE dbo.UserSessions SET RevokedAtUtc = SYSUTCDATETIME() "
                "WHERE SessionId = ? AND UserId = ? AND RevokedAtUtc IS NULL",
                session_id,
                user_id,
            )
        connection.commit()


def change_user_password(
    *, user_id: str, current_session_id: str, password_hash: str
) -> None:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "UPDATE dbo.Users SET PasswordHash = ?, MustChangePassword = 0, "
                "UpdatedAtUtc = SYSUTCDATETIME() WHERE UserId = ?",
                password_hash,
                user_id,
            )
            cursor.execute(
                "UPDATE dbo.UserSessions SET RevokedAtUtc = SYSUTCDATETIME() "
                "WHERE UserId = ? AND SessionId <> ? AND RevokedAtUtc IS NULL",
                user_id,
                current_session_id,
            )
        connection.commit()


def _employee_dict(row) -> dict[str, Any]:
    return {
        "user_id": str(row[0]),
        "full_name": row[1],
        "email": row[2],
        "phone_number": row[3],
        "is_active": bool(row[4]),
        "must_change_password": bool(row[5]),
        "created_at_utc": row[6],
        "last_login_at_utc": row[7],
        "role_names": [],
    }


def _attach_role_names(connection, employees: list[dict[str, Any]]) -> None:
    if not employees:
        return
    user_ids = [employee["user_id"] for employee in employees]
    placeholders = ", ".join("?" for _ in user_ids)
    sql = f"""
        SELECT ur.UserId, r.RoleName
        FROM dbo.UserRoles AS ur
        INNER JOIN dbo.Roles AS r ON r.RoleId = ur.RoleId
        WHERE ur.UserId IN ({placeholders}) AND r.IsActive = 1
        ORDER BY r.RoleName
    """
    employee_by_id = {employee["user_id"]: employee for employee in employees}
    with closing(connection.cursor()) as cursor:
        cursor.execute(sql, tuple(user_ids))
        for user_id, role_name in cursor.fetchall():
            employee_by_id[str(user_id)]["role_names"].append(role_name)


def list_employees(*, offset: int, limit: int) -> list[dict[str, Any]]:
    sql = """
        SELECT UserId, FullName, Email, PhoneNumber, IsActive,
               MustChangePassword, CreatedAtUtc, LastLoginAtUtc
        FROM dbo.Users AS u
        WHERE EXISTS
        (
            SELECT 1
            FROM dbo.UserRoles AS ur
            INNER JOIN dbo.Roles AS r ON r.RoleId = ur.RoleId
            WHERE ur.UserId = u.UserId AND r.IsActive = 1
        )
        ORDER BY CreatedAtUtc DESC, UserId
        OFFSET ? ROWS FETCH NEXT ? ROWS ONLY
    """
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(sql, offset, limit)
            employees = [_employee_dict(row) for row in cursor.fetchall()]
        _attach_role_names(connection, employees)
    return employees


def get_employee(user_id: str) -> dict[str, Any] | None:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "SELECT UserId, FullName, Email, PhoneNumber, IsActive, "
                "MustChangePassword, CreatedAtUtc, LastLoginAtUtc "
                "FROM dbo.Users AS u WHERE UserId = ? AND EXISTS "
                "(SELECT 1 FROM dbo.UserRoles AS ur "
                "INNER JOIN dbo.Roles AS r ON r.RoleId = ur.RoleId "
                "WHERE ur.UserId = u.UserId AND r.IsActive = 1)",
                user_id,
            )
            row = cursor.fetchone()
        if row is None:
            return None
        employee = _employee_dict(row)
        _attach_role_names(connection, [employee])
    return employee


def _resolve_role_ids(cursor, role_names: list[str]) -> list[int]:
    placeholders = ", ".join("?" for _ in role_names)
    cursor.execute(
        f"SELECT RoleId, RoleName FROM dbo.Roles "
        f"WHERE IsActive = 1 AND RoleName IN ({placeholders})",
        tuple(role_names),
    )
    found = cursor.fetchall()
    found_by_name = {row[1].casefold(): int(row[0]) for row in found}
    missing = [name for name in role_names if name.casefold() not in found_by_name]
    if missing:
        raise ValueError(f"Unknown or inactive role(s): {', '.join(missing)}")
    return [found_by_name[name.casefold()] for name in role_names]


def create_employee(
    *,
    full_name: str,
    email: str | None,
    phone_number: str | None,
    password_hash: str,
    role_names: list[str],
) -> str:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            role_ids = _resolve_role_ids(cursor, role_names)
            cursor.execute(
                "INSERT INTO dbo.Users "
                "(FullName, Email, PhoneNumber, PasswordHash, IsActive, MustChangePassword) "
                "OUTPUT CONVERT(NVARCHAR(36), INSERTED.UserId) "
                "VALUES (?, ?, ?, ?, 1, 1)",
                full_name,
                email,
                phone_number,
                password_hash,
            )
            user_id = str(cursor.fetchone()[0])
            for role_id in role_ids:
                cursor.execute(
                    "INSERT INTO dbo.UserRoles (UserId, RoleId) VALUES (?, ?)",
                    user_id,
                    role_id,
                )
        connection.commit()
    return user_id


def update_employee(user_id: str, changes: dict[str, Any]) -> bool:
    column_names = {
        "full_name": "FullName",
        "email": "Email",
        "phone_number": "PhoneNumber",
        "is_active": "IsActive",
    }
    updates = [(column_names[key], value) for key, value in changes.items() if key in column_names]
    if not updates:
        return get_employee(user_id) is not None
    assignments = ", ".join(f"{column} = ?" for column, _ in updates)
    params = [value for _, value in updates]
    params.append(user_id)
    sql = (
        f"UPDATE dbo.Users SET {assignments}, UpdatedAtUtc = SYSUTCDATETIME() "
        "WHERE UserId = ?"
    )
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(sql, tuple(params))
            updated = cursor.rowcount > 0
        connection.commit()
    return updated


def replace_employee_roles(user_id: str, role_names: list[str]) -> bool:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute("SELECT 1 FROM dbo.Users WHERE UserId = ?", user_id)
            if cursor.fetchone() is None:
                return False
            role_ids = _resolve_role_ids(cursor, role_names)
            cursor.execute("DELETE FROM dbo.UserRoles WHERE UserId = ?", user_id)
            for role_id in role_ids:
                cursor.execute(
                    "INSERT INTO dbo.UserRoles (UserId, RoleId) VALUES (?, ?)",
                    user_id,
                    role_id,
                )
        connection.commit()
    return True


def list_roles() -> list[dict[str, Any]]:
    sql = """
        SELECT r.RoleId, r.RoleName, r.Description, r.IsSystemRole, r.IsActive,
               r.DeletedAtUtc, p.PermissionCode
        FROM dbo.Roles AS r
        LEFT JOIN dbo.RolePermissions AS rp ON rp.RoleId = r.RoleId
        LEFT JOIN dbo.Permissions AS p ON p.PermissionId = rp.PermissionId AND p.IsActive = 1
        ORDER BY r.RoleName, p.PermissionCode
    """
    roles_by_id: dict[int, dict[str, Any]] = {}
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(sql)
            for row in cursor.fetchall():
                role_id = int(row[0])
                role = roles_by_id.setdefault(
                    role_id,
                    {
                        "role_id": role_id,
                        "role_name": row[1],
                        "description": row[2],
                        "is_system_role": bool(row[3]),
                        "is_active": bool(row[4]),
                        "deleted_at_utc": row[5],
                        "permission_codes": [],
                    },
                )
                if row[6]:
                    role["permission_codes"].append(row[6])
    return list(roles_by_id.values())


def list_permissions() -> list[dict[str, Any]]:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "SELECT PermissionId, PermissionCode, Description, IsActive "
                "FROM dbo.Permissions ORDER BY PermissionCode"
            )
            return [
                {
                    "permission_id": int(row[0]),
                    "permission_code": row[1],
                    "description": row[2],
                    "is_active": bool(row[3]),
                }
                for row in cursor.fetchall()
            ]


def _resolve_permission_ids(cursor, permission_codes: list[str]) -> list[int]:
    if not permission_codes:
        return []
    placeholders = ", ".join("?" for _ in permission_codes)
    cursor.execute(
        f"SELECT PermissionId, PermissionCode FROM dbo.Permissions "
        f"WHERE IsActive = 1 AND PermissionCode IN ({placeholders})",
        tuple(permission_codes),
    )
    found = cursor.fetchall()
    found_by_code = {row[1].casefold(): int(row[0]) for row in found}
    missing = [code for code in permission_codes if code.casefold() not in found_by_code]
    if missing:
        raise ValueError(f"Unknown or inactive permission(s): {', '.join(missing)}")
    return [found_by_code[code.casefold()] for code in permission_codes]


def create_role(
    *, role_name: str, description: str | None, permission_codes: list[str]
) -> int:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            permission_ids = _resolve_permission_ids(cursor, permission_codes)
            cursor.execute(
                "INSERT INTO dbo.Roles (RoleName, Description, IsSystemRole, IsActive) "
                "OUTPUT INSERTED.RoleId VALUES (?, ?, 0, 1)",
                role_name,
                description,
            )
            role_id = int(cursor.fetchone()[0])
            for permission_id in permission_ids:
                cursor.execute(
                    "INSERT INTO dbo.RolePermissions (RoleId, PermissionId) VALUES (?, ?)",
                    role_id,
                    permission_id,
                )
        connection.commit()
    return role_id


def replace_role_permissions(role_id: int, permission_codes: list[str]) -> bool:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "SELECT IsSystemRole, IsActive FROM dbo.Roles WHERE RoleId = ?",
                role_id,
            )
            role_row = cursor.fetchone()
            if role_row is None:
                return False
            if bool(role_row[0]):
                raise ValueError("Permissions on a system role cannot be replaced")
            if not bool(role_row[1]):
                raise ValueError("Restore this role before changing its permissions")
            permission_ids = _resolve_permission_ids(cursor, permission_codes)
            cursor.execute("DELETE FROM dbo.RolePermissions WHERE RoleId = ?", role_id)
            for permission_id in permission_ids:
                cursor.execute(
                    "INSERT INTO dbo.RolePermissions (RoleId, PermissionId) VALUES (?, ?)",
                    role_id,
                    permission_id,
                )
        connection.commit()
    return True


def set_role_active(role_id: int, is_active: bool) -> bool:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "SELECT IsSystemRole, IsActive FROM dbo.Roles WHERE RoleId = ?",
                role_id,
            )
            role_row = cursor.fetchone()
            if role_row is None:
                return False
            if bool(role_row[0]):
                raise ValueError("System roles cannot be removed or restored")
            if is_active:
                cursor.execute(
                    "UPDATE dbo.Roles SET IsActive = 1, DeletedAtUtc = NULL "
                    "WHERE RoleId = ?",
                    role_id,
                )
            else:
                cursor.execute(
                    "UPDATE dbo.Roles SET IsActive = 0, "
                    "DeletedAtUtc = COALESCE(DeletedAtUtc, SYSUTCDATETIME()) "
                    "WHERE RoleId = ?",
                    role_id,
                )
        connection.commit()
    return True


def create_permission(*, permission_code: str, description: str | None) -> int:
    with closing(connect_sql_server()) as connection:
        with closing(connection.cursor()) as cursor:
            cursor.execute(
                "INSERT INTO dbo.Permissions (PermissionCode, Description, IsActive) "
                "OUTPUT INSERTED.PermissionId VALUES (?, ?, 1)",
                permission_code,
                description,
            )
            permission_id = int(cursor.fetchone()[0])
        connection.commit()
    return permission_id
