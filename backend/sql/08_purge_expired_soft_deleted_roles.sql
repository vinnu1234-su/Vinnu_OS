/*
   Run manually in SSMS when you want to permanently remove roles that have
   been soft-deleted for at least 30 days. This keeps all database maintenance
   under your control; the backend does not run this automatically.
*/
USE [VinnuOS];
GO

SET XACT_ABORT ON;
BEGIN TRANSACTION;

DECLARE @ExpiredRoleIds TABLE (RoleId INT PRIMARY KEY);

INSERT INTO @ExpiredRoleIds (RoleId)
SELECT RoleId
FROM dbo.Roles
WHERE IsActive = 0
  AND DeletedAtUtc IS NOT NULL
  AND DeletedAtUtc <= DATEADD(DAY, -30, SYSUTCDATETIME());

DELETE user_role
FROM dbo.UserRoles AS user_role
INNER JOIN @ExpiredRoleIds AS expired ON expired.RoleId = user_role.RoleId;

DELETE role_permission
FROM dbo.RolePermissions AS role_permission
INNER JOIN @ExpiredRoleIds AS expired ON expired.RoleId = role_permission.RoleId;

DELETE role_row
FROM dbo.Roles AS role_row
INNER JOIN @ExpiredRoleIds AS expired ON expired.RoleId = role_row.RoleId;

SELECT RoleId FROM @ExpiredRoleIds ORDER BY RoleId;
COMMIT TRANSACTION;
GO
