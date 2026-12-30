/*
   Platform role definitions. Run manually in SSMS after the identity schema
   and first Platform Admin seed. This query is safe to run more than once.
*/
USE [VinnuOS];
GO

DECLARE @RoleDefinitions TABLE
(
    RoleName NVARCHAR(100) NOT NULL,
    Description NVARCHAR(500) NOT NULL
);

INSERT INTO @RoleDefinitions (RoleName, Description)
VALUES
    (N'Platform Admin', N'Platform-wide administration dashboard and management'),
    (N'Admin', N'Administrative dashboard and platform operations'),
    (N'Retailer', N'Retailer workspace'),
    (N'User', N'User workspace'),
    (N'Customer', N'Customer workspace'),
    (N'Employee', N'Employee workspace'),
    (N'Sales Employee', N'Sales workspace'),
    (N'Revenue Employee', N'Revenue reporting workspace'),
    (N'Product Manager', N'Product management workspace'),
    (N'Manager', N'Manager workspace');

INSERT INTO dbo.Roles (RoleName, Description, IsSystemRole, IsActive)
SELECT definition.RoleName, definition.Description, 0, 1
FROM @RoleDefinitions AS definition
WHERE NOT EXISTS
(
    SELECT 1
    FROM dbo.Roles AS existing
    WHERE existing.RoleName = definition.RoleName
);
GO

DECLARE @RolePermissionDefinitions TABLE
(
    RoleName NVARCHAR(100) NOT NULL,
    PermissionCode NVARCHAR(150) NOT NULL
);

/* All named workspaces can open the platform dashboard shell. */
INSERT INTO @RolePermissionDefinitions (RoleName, PermissionCode)
SELECT RoleName, N'platform.dashboard.read'
FROM (VALUES
    (N'Platform Admin'), (N'Admin'), (N'Retailer'), (N'User'),
    (N'Customer'), (N'Employee'), (N'Sales Employee'),
    (N'Revenue Employee'), (N'Product Manager'), (N'Manager'),
    (N'PlatformSuperAdmin')
) AS dashboard_roles (RoleName);

INSERT INTO @RolePermissionDefinitions (RoleName, PermissionCode)
VALUES
    (N'Platform Admin', N'platform.users.read'),
    (N'Platform Admin', N'platform.users.create'),
    (N'Platform Admin', N'platform.users.update'),
    (N'Platform Admin', N'platform.roles.read'),
    (N'Platform Admin', N'platform.roles.manage'),
    (N'Platform Admin', N'platform.permissions.manage'),
    (N'Platform Admin', N'platform.retailers.read'),
    (N'Platform Admin', N'platform.retailers.manage'),
    (N'Platform Admin', N'platform.revenue.read'),
    (N'Platform Admin', N'platform.audit.read'),
    (N'Admin', N'platform.users.read'),
    (N'Admin', N'platform.users.create'),
    (N'Admin', N'platform.users.update'),
    (N'Admin', N'platform.roles.read'),
    (N'Admin', N'platform.roles.manage'),
    (N'Admin', N'platform.permissions.manage'),
    (N'Retailer', N'platform.retailers.read'),
    (N'Retailer', N'platform.retailers.manage'),
    (N'Sales Employee', N'platform.revenue.read'),
    (N'Revenue Employee', N'platform.revenue.read'),
    (N'Manager', N'platform.users.read'),
    (N'Manager', N'platform.roles.read'),
    (N'Manager', N'platform.retailers.read'),
    (N'Manager', N'platform.revenue.read');

/* Keep the original bootstrap role fully capable as well. */
INSERT INTO @RolePermissionDefinitions (RoleName, PermissionCode)
SELECT N'PlatformSuperAdmin', PermissionCode
FROM dbo.Permissions
WHERE PermissionCode LIKE N'platform.%';

INSERT INTO dbo.RolePermissions (RoleId, PermissionId)
SELECT DISTINCT role_row.RoleId, permission_row.PermissionId
FROM @RolePermissionDefinitions AS definition
INNER JOIN dbo.Roles AS role_row ON role_row.RoleName = definition.RoleName
INNER JOIN dbo.Permissions AS permission_row
    ON permission_row.PermissionCode = definition.PermissionCode
   AND permission_row.IsActive = 1
WHERE NOT EXISTS
(
    SELECT 1
    FROM dbo.RolePermissions AS existing
    WHERE existing.RoleId = role_row.RoleId
      AND existing.PermissionId = permission_row.PermissionId
);
GO

SELECT role_row.RoleName, role_row.IsActive, permission_row.PermissionCode
FROM dbo.Roles AS role_row
LEFT JOIN dbo.RolePermissions AS role_permission ON role_permission.RoleId = role_row.RoleId
LEFT JOIN dbo.Permissions AS permission_row
    ON permission_row.PermissionId = role_permission.PermissionId
WHERE role_row.RoleName IN
(
    N'Platform Admin', N'Admin', N'Retailer', N'User', N'Customer',
    N'Employee', N'Sales Employee', N'Revenue Employee', N'Product Manager',
    N'Manager', N'PlatformSuperAdmin'
)
ORDER BY role_row.RoleName, permission_row.PermissionCode;
GO
