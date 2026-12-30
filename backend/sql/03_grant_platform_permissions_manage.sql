/*
   Run manually in SSMS if the Platform Admin smoke test reports that the
   signed-in PlatformSuperAdmin is missing platform.permissions.manage.
   This query creates the permission and role mapping only when missing.
*/
USE [VinnuOS];
GO

IF NOT EXISTS
(
    SELECT 1
    FROM dbo.Permissions
    WHERE PermissionCode = N'platform.permissions.manage'
)
BEGIN
    INSERT INTO dbo.Permissions (PermissionCode, Description, IsActive)
    VALUES
    (
        N'platform.permissions.manage',
        N'Create platform permission codes',
        1
    );
END;
GO

UPDATE dbo.Permissions
SET IsActive = 1
WHERE PermissionCode = N'platform.permissions.manage';
GO

INSERT INTO dbo.RolePermissions (RoleId, PermissionId)
SELECT role_row.RoleId, permission_row.PermissionId
FROM dbo.Roles AS role_row
CROSS JOIN dbo.Permissions AS permission_row
WHERE role_row.RoleName = N'PlatformSuperAdmin'
  AND role_row.IsActive = 1
  AND permission_row.PermissionCode = N'platform.permissions.manage'
  AND permission_row.IsActive = 1
  AND NOT EXISTS
  (
      SELECT 1
      FROM dbo.RolePermissions AS existing
      WHERE existing.RoleId = role_row.RoleId
        AND existing.PermissionId = permission_row.PermissionId
  );
GO

SELECT
    CONVERT(NVARCHAR(128), SERVERPROPERTY('ServerName')) AS ServerName,
    DB_NAME() AS DatabaseName,
    role_row.RoleName,
    permission_row.PermissionCode,
    permission_row.IsActive
FROM dbo.Roles AS role_row
INNER JOIN dbo.RolePermissions AS role_permission
    ON role_permission.RoleId = role_row.RoleId
INNER JOIN dbo.Permissions AS permission_row
    ON permission_row.PermissionId = role_permission.PermissionId
WHERE role_row.RoleName = N'PlatformSuperAdmin'
  AND permission_row.PermissionCode = N'platform.permissions.manage';
GO
