/*
   Run manually after 01_platform_admin_identity_schema.sql.
   The initial password is stored as a PBKDF2-SHA256 hash, not plaintext.
   The first successful login is required to change that password.
*/
USE [VinnuOS];
GO

IF NOT EXISTS (SELECT 1 FROM dbo.Roles WHERE RoleName = N'Platform Admin')
BEGIN
    INSERT INTO dbo.Roles (RoleName, Description, IsSystemRole, IsActive)
    VALUES (N'Platform Admin', N'Full platform administration access', 1, 1);
END;
GO

UPDATE dbo.Roles SET IsSystemRole = 1, IsActive = 1, DeletedAtUtc = NULL
WHERE RoleName = N'Platform Admin';
GO

INSERT INTO dbo.Permissions (PermissionCode, Description)
SELECT src.PermissionCode, src.Description
FROM
(
    VALUES
        (N'platform.dashboard.read', N'View the platform administration dashboard'),
        (N'platform.users.read', N'View platform users'),
        (N'platform.users.create', N'Create platform users'),
        (N'platform.users.update', N'Update and deactivate platform users'),
        (N'platform.roles.read', N'View platform roles and permissions'),
        (N'platform.roles.manage', N'Create roles and assign permissions'),
        (N'platform.permissions.manage', N'Create platform permission codes'),
        (N'platform.retailers.read', N'View retailer tenants'),
        (N'platform.retailers.manage', N'Manage retailer tenants'),
        (N'platform.revenue.read', N'View platform revenue reports'),
        (N'platform.audit.read', N'View platform audit records')
) AS src (PermissionCode, Description)
WHERE NOT EXISTS
(
    SELECT 1 FROM dbo.Permissions AS existing
    WHERE existing.PermissionCode = src.PermissionCode
);
GO

INSERT INTO dbo.RolePermissions (RoleId, PermissionId)
SELECT r.RoleId, p.PermissionId
FROM dbo.Roles AS r
CROSS JOIN dbo.Permissions AS p
WHERE r.RoleName = N'Platform Admin'
  AND p.PermissionCode LIKE N'platform.%'
  AND NOT EXISTS
  (
      SELECT 1 FROM dbo.RolePermissions AS existing
      WHERE existing.RoleId = r.RoleId
        AND existing.PermissionId = p.PermissionId
  );
GO

IF NOT EXISTS
(
    SELECT 1 FROM dbo.Users
    WHERE Email = N'vinuthna433434@gmail.com' OR PhoneNumber = N'9014908994'
)
BEGIN
    INSERT INTO dbo.Users
    (
        FullName, Email, PhoneNumber, PasswordHash, IsActive, MustChangePassword
    )
    VALUES
    (
        N'Vinnu',
        N'vinuthna433434@gmail.com',
        N'9014908994',
        N'pbkdf2_sha256$600000$PDrAYxjgBDEmueFIcJLB8w$F0D_FGNzwJ2khEooU90osi0XQyLTZolYFFwB_CE_ZxM',
        1,
        1
    );
END;
GO

INSERT INTO dbo.UserRoles (UserId, RoleId)
SELECT u.UserId, r.RoleId
FROM dbo.Users AS u
CROSS JOIN dbo.Roles AS r
WHERE u.Email = N'vinuthna433434@gmail.com'
  AND r.RoleName = N'Platform Admin'
  AND NOT EXISTS
  (
      SELECT 1 FROM dbo.UserRoles AS existing
      WHERE existing.UserId = u.UserId AND existing.RoleId = r.RoleId
  );
GO

SELECT UserId, FullName, Email, PhoneNumber, MustChangePassword
FROM dbo.Users
WHERE Email = N'vinuthna433434@gmail.com';
GO
