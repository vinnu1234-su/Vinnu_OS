/*
   Platform Admin identity schema for the VinnuOS platform database.
   Review and run manually in SSMS. FastAPI never executes this file.
*/
USE [VinnuOS];
GO

IF OBJECT_ID(N'dbo.Users', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Users
    (
        UserId              UNIQUEIDENTIFIER NOT NULL
            CONSTRAINT DF_Users_UserId DEFAULT NEWSEQUENTIALID(),
        FullName            NVARCHAR(150) NOT NULL,
        Email               NVARCHAR(320) NULL,
        PhoneNumber         NVARCHAR(32) NULL,
        PasswordHash        NVARCHAR(255) NOT NULL,
        IsActive            BIT NOT NULL CONSTRAINT DF_Users_IsActive DEFAULT (1),
        MustChangePassword  BIT NOT NULL CONSTRAINT DF_Users_MustChangePassword DEFAULT (0),
        CreatedAtUtc        DATETIME2(3) NOT NULL
            CONSTRAINT DF_Users_CreatedAtUtc DEFAULT SYSUTCDATETIME(),
        UpdatedAtUtc        DATETIME2(3) NOT NULL
            CONSTRAINT DF_Users_UpdatedAtUtc DEFAULT SYSUTCDATETIME(),
        LastLoginAtUtc      DATETIME2(3) NULL,

        CONSTRAINT PK_Users PRIMARY KEY (UserId),
        CONSTRAINT CK_Users_EmailOrPhone CHECK (Email IS NOT NULL OR PhoneNumber IS NOT NULL)
    );
END;
GO

IF NOT EXISTS
(
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.Users') AND name = N'UX_Users_Email'
)
    CREATE UNIQUE INDEX UX_Users_Email ON dbo.Users (Email) WHERE Email IS NOT NULL;
GO

IF NOT EXISTS
(
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.Users') AND name = N'UX_Users_PhoneNumber'
)
    CREATE UNIQUE INDEX UX_Users_PhoneNumber ON dbo.Users (PhoneNumber) WHERE PhoneNumber IS NOT NULL;
GO

IF OBJECT_ID(N'dbo.Roles', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Roles
    (
        RoleId       INT IDENTITY(1, 1) NOT NULL,
        RoleName     NVARCHAR(100) NOT NULL,
        Description  NVARCHAR(500) NULL,
        IsSystemRole BIT NOT NULL CONSTRAINT DF_Roles_IsSystemRole DEFAULT (0),
        IsActive     BIT NOT NULL CONSTRAINT DF_Roles_IsActive DEFAULT (1),
        DeletedAtUtc DATETIME2(3) NULL,
        CreatedAtUtc DATETIME2(3) NOT NULL
            CONSTRAINT DF_Roles_CreatedAtUtc DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_Roles PRIMARY KEY (RoleId),
        CONSTRAINT UQ_Roles_RoleName UNIQUE (RoleName)
    );
END;
GO

IF OBJECT_ID(N'dbo.Permissions', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Permissions
    (
        PermissionId   INT IDENTITY(1, 1) NOT NULL,
        PermissionCode NVARCHAR(150) NOT NULL,
        Description    NVARCHAR(500) NULL,
        IsActive       BIT NOT NULL CONSTRAINT DF_Permissions_IsActive DEFAULT (1),
        CreatedAtUtc   DATETIME2(3) NOT NULL
            CONSTRAINT DF_Permissions_CreatedAtUtc DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_Permissions PRIMARY KEY (PermissionId),
        CONSTRAINT UQ_Permissions_PermissionCode UNIQUE (PermissionCode)
    );
END;
GO

IF OBJECT_ID(N'dbo.UserRoles', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.UserRoles
    (
        UserId     UNIQUEIDENTIFIER NOT NULL,
        RoleId     INT NOT NULL,
        AssignedAtUtc DATETIME2(3) NOT NULL
            CONSTRAINT DF_UserRoles_AssignedAtUtc DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_UserRoles PRIMARY KEY (UserId, RoleId),
        CONSTRAINT FK_UserRoles_Users FOREIGN KEY (UserId) REFERENCES dbo.Users (UserId),
        CONSTRAINT FK_UserRoles_Roles FOREIGN KEY (RoleId) REFERENCES dbo.Roles (RoleId)
    );
END;
GO

IF OBJECT_ID(N'dbo.RolePermissions', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.RolePermissions
    (
        RoleId       INT NOT NULL,
        PermissionId INT NOT NULL,
        GrantedAtUtc DATETIME2(3) NOT NULL
            CONSTRAINT DF_RolePermissions_GrantedAtUtc DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_RolePermissions PRIMARY KEY (RoleId, PermissionId),
        CONSTRAINT FK_RolePermissions_Roles FOREIGN KEY (RoleId) REFERENCES dbo.Roles (RoleId),
        CONSTRAINT FK_RolePermissions_Permissions FOREIGN KEY (PermissionId)
            REFERENCES dbo.Permissions (PermissionId)
    );
END;
GO

IF OBJECT_ID(N'dbo.UserSessions', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.UserSessions
    (
        SessionId                  UNIQUEIDENTIFIER NOT NULL
            CONSTRAINT DF_UserSessions_SessionId DEFAULT NEWSEQUENTIALID(),
        UserId                     UNIQUEIDENTIFIER NOT NULL,
        TokenHash                  CHAR(64) NOT NULL,
        CreatedAtUtc               DATETIME2(3) NOT NULL
            CONSTRAINT DF_UserSessions_CreatedAtUtc DEFAULT SYSUTCDATETIME(),
        ExpiresAtUtc               DATETIME2(3) NOT NULL,
        LastUsedAtUtc              DATETIME2(3) NOT NULL,
        RevokedAtUtc               DATETIME2(3) NULL,
        UserAgent                  NVARCHAR(1024) NULL,
        ClientIp                   VARCHAR(45) NULL,
        BrowserName                NVARCHAR(128) NULL,
        BrowserVersion             NVARCHAR(64) NULL,
        EngineName                 NVARCHAR(128) NULL,
        EngineVersion              NVARCHAR(64) NULL,
        OSName                     NVARCHAR(128) NULL,
        OSVersion                  NVARCHAR(64) NULL,
        DeviceType                 NVARCHAR(64) NULL,
        DevicePlatform             NVARCHAR(128) NULL,
        TimeZone                   NVARCHAR(128) NULL,
        NetworkName                NVARCHAR(200) NULL,
        NetworkCountry             NVARCHAR(100) NULL,
        NetworkRegion              NVARCHAR(100) NULL,
        CountryCode                NVARCHAR(8) NULL,
        Country                    NVARCHAR(100) NULL,
        State                      NVARCHAR(100) NULL,
        City                       NVARCHAR(100) NULL,
        PostalCode                 NVARCHAR(24) NULL,
        Latitude                   DECIMAL(9, 6) NULL,
        Longitude                  DECIMAL(9, 6) NULL,
        CurrencyCode               CHAR(3) NULL,
        LocationPermissionGranted  BIT NOT NULL
            CONSTRAINT DF_UserSessions_LocationPermission DEFAULT (0),
        LocationCapturedAtUtc      DATETIME2(3) NULL,

        CONSTRAINT PK_UserSessions PRIMARY KEY (SessionId),
        CONSTRAINT UQ_UserSessions_TokenHash UNIQUE (TokenHash),
        CONSTRAINT FK_UserSessions_Users FOREIGN KEY (UserId) REFERENCES dbo.Users (UserId),
        CONSTRAINT CK_UserSessions_Latitude CHECK (Latitude IS NULL OR Latitude BETWEEN -90 AND 90),
        CONSTRAINT CK_UserSessions_Longitude CHECK (Longitude IS NULL OR Longitude BETWEEN -180 AND 180),
        CONSTRAINT CK_UserSessions_LocationConsent CHECK
        (
            (Latitude IS NULL AND Longitude IS NULL)
            OR (Latitude IS NOT NULL AND Longitude IS NOT NULL AND LocationPermissionGranted = 1)
        )
    );
END;
GO

IF NOT EXISTS
(
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.UserSessions') AND name = N'IX_UserSessions_User_Expires'
)
    CREATE INDEX IX_UserSessions_User_Expires
        ON dbo.UserSessions (UserId, ExpiresAtUtc DESC);
GO
