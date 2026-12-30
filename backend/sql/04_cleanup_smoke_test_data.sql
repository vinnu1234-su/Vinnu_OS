/*
   Run manually in SSMS after the Platform Admin smoke test.
   Deletes only records that use the smoke-test naming prefixes.
*/
USE [VinnuOS];
GO

BEGIN TRANSACTION;

DELETE session_row
FROM dbo.UserSessions AS session_row
INNER JOIN dbo.Users AS user_row ON user_row.UserId = session_row.UserId
WHERE user_row.Email LIKE N'smoke.%@example.invalid';

DELETE user_role
FROM dbo.UserRoles AS user_role
INNER JOIN dbo.Users AS user_row ON user_row.UserId = user_role.UserId
WHERE user_row.Email LIKE N'smoke.%@example.invalid';

DELETE FROM dbo.Users
WHERE Email LIKE N'smoke.%@example.invalid';

DELETE role_permission
FROM dbo.RolePermissions AS role_permission
INNER JOIN dbo.Roles AS role_row ON role_row.RoleId = role_permission.RoleId
WHERE role_row.RoleName LIKE N'SmokeTestRole[_]%';

DELETE role_permission
FROM dbo.RolePermissions AS role_permission
INNER JOIN dbo.Permissions AS permission_row
    ON permission_row.PermissionId = role_permission.PermissionId
WHERE permission_row.PermissionCode LIKE N'smoketest.%';

DELETE FROM dbo.Roles
WHERE RoleName LIKE N'SmokeTestRole[_]%';

DELETE FROM dbo.Permissions
WHERE PermissionCode LIKE N'smoketest.%';

COMMIT TRANSACTION;
GO

SELECT
    (SELECT COUNT(*) FROM dbo.Users
     WHERE Email LIKE N'smoke.%@example.invalid') AS RemainingSmokeEmployees,
    (SELECT COUNT(*) FROM dbo.Roles
     WHERE RoleName LIKE N'SmokeTestRole[_]%') AS RemainingSmokeRoles,
    (SELECT COUNT(*) FROM dbo.Permissions
     WHERE PermissionCode LIKE N'smoketest.%') AS RemainingSmokePermissions;
GO
