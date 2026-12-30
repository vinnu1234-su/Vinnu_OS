/*
   Email OTP challenges for Platform Admin password resets.
   Review and run manually in SSMS after 01_platform_admin_identity_schema.sql.
   FastAPI never creates or migrates this table at startup.
*/
USE [VinnuOS];
GO

IF OBJECT_ID(N'dbo.PasswordResetOtps', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.PasswordResetOtps
    (
        ResetId        UNIQUEIDENTIFIER NOT NULL
            CONSTRAINT DF_PasswordResetOtps_ResetId DEFAULT NEWSEQUENTIALID(),
        UserId         UNIQUEIDENTIFIER NOT NULL,
        CodeHash       CHAR(64) NOT NULL,
        CreatedAtUtc   DATETIME2(3) NOT NULL
            CONSTRAINT DF_PasswordResetOtps_CreatedAtUtc DEFAULT SYSUTCDATETIME(),
        ExpiresAtUtc   DATETIME2(3) NOT NULL,
        VerifiedAtUtc  DATETIME2(3) NULL,
        ConsumedAtUtc  DATETIME2(3) NULL,
        FailedAttempts TINYINT NOT NULL
            CONSTRAINT DF_PasswordResetOtps_FailedAttempts DEFAULT (0),
        RequestIp      VARCHAR(45) NULL,

        CONSTRAINT PK_PasswordResetOtps PRIMARY KEY (ResetId),
        CONSTRAINT FK_PasswordResetOtps_Users FOREIGN KEY (UserId)
            REFERENCES dbo.Users (UserId),
        CONSTRAINT CK_PasswordResetOtps_FailedAttempts CHECK (FailedAttempts <= 5),
        CONSTRAINT CK_PasswordResetOtps_Expiry CHECK (ExpiresAtUtc > CreatedAtUtc)
    );
END;
GO

IF NOT EXISTS
(
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.PasswordResetOtps')
      AND name = N'IX_PasswordResetOtps_User_Created'
)
    CREATE INDEX IX_PasswordResetOtps_User_Created
        ON dbo.PasswordResetOtps (UserId, CreatedAtUtc DESC)
        INCLUDE (ExpiresAtUtc, VerifiedAtUtc, ConsumedAtUtc, FailedAttempts);
GO

IF NOT EXISTS
(
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.PasswordResetOtps')
      AND name = N'IX_PasswordResetOtps_Ip_Created'
)
    CREATE INDEX IX_PasswordResetOtps_Ip_Created
        ON dbo.PasswordResetOtps (RequestIp, CreatedAtUtc DESC)
        WHERE RequestIp IS NOT NULL;
GO
