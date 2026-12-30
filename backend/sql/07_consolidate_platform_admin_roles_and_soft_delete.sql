/*
   Run manually in SSMS before starting the updated Platform Admin service.
   Keeps Platform Admin as the one canonical platform administrator role,
   moves memberships/permissions from PlatformSuperAdmin, then soft-deletes
   the legacy duplicate for 30 days.
*/
USE [VinnuOS];
GO

IF COL_LENGTH(N'dbo.Roles', N'DeletedAtUtc') IS NULL
    ALTER TABLE dbo.Roles ADD DeletedAtUtc DATETIME2(3) NULL;
GO

SET XACT_ABORT ON;
BEGIN TRANSACTION;

IF NOT EXISTS (SELECT 1 FROM dbo.Roles WHERE RoleName = N'Platform Admin')
BEGIN
    INSERT INTO dbo.Roles (RoleName, Description, IsSystemRole, IsActive)
    VALUES (N'Platform Admin', N'Full platform administration access', 1, 1);
END;

UPDATE dbo.Roles
SET IsSystemRole = 1, IsActive = 1, DeletedAtUtc = NULL,
    Description = N'Full platform administration access'
WHERE RoleName = N'Platform Admin';

/* Preserve every permission from the legacy bootstrap role. */
INSERT INTO dbo.RolePermissions (RoleId, PermissionId)
SELECT canonical.RoleId, legacy_permission.PermissionId
FROM dbo.Roles AS legacy
INNER JOIN dbo.RolePermissions AS legacy_permission ON legacy_permission.RoleId = legacy.RoleId
INNER JOIN dbo.Roles AS canonical ON canonical.RoleName = N'Platform Admin'
WHERE legacy.RoleName = N'PlatformSuperAdmin'
  AND NOT EXISTS
  (
      SELECT 1 FROM dbo.RolePermissions AS existing
      WHERE existing.RoleId = canonical.RoleId
        AND existing.PermissionId = legacy_permission.PermissionId
  );

/* Move existing users to the canonical role without duplicating memberships. */
INSERT INTO dbo.UserRoles (UserId, RoleId)
SELECT legacy_users.UserId, canonical.RoleId
FROM dbo.Roles AS legacy
INNER JOIN dbo.UserRoles AS legacy_users ON legacy_users.RoleId = legacy.RoleId
INNER JOIN dbo.Roles AS canonical ON canonical.RoleName = N'Platform Admin'
WHERE legacy.RoleName = N'PlatformSuperAdmin'
  AND NOT EXISTS
  (
      SELECT 1 FROM dbo.UserRoles AS existing
      WHERE existing.UserId = legacy_users.UserId
        AND existing.RoleId = canonical.RoleId
  );

UPDATE dbo.Roles
SET IsActive = 0,
    DeletedAtUtc = COALESCE(DeletedAtUtc, SYSUTCDATETIME()),
    Description = N'Legacy role replaced by Platform Admin'
WHERE RoleName = N'PlatformSuperAdmin';

COMMIT TRANSACTION;

SELECT RoleName, IsSystemRole, IsActive, DeletedAtUtc
FROM dbo.Roles
WHERE RoleName IN (N'Platform Admin', N'PlatformSuperAdmin')
ORDER BY RoleName;
GO
