/*
   Run this script yourself in SSMS after selecting/connecting to the VinnuOS
   LocalDB instance. This script is not executed by the FastAPI application.
*/
USE [VinnuOS];
GO

IF OBJECT_ID(N'dbo.AuditLogs', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.AuditLogs
    (
        AuditLogId   BIGINT IDENTITY(1, 1) NOT NULL,
        OccurredAtUtc DATETIME2(3) NOT NULL
            CONSTRAINT DF_AuditLogs_OccurredAtUtc DEFAULT SYSUTCDATETIME(),
        ActorId      NVARCHAR(128) NULL,
        ActionName   NVARCHAR(100) NOT NULL,
        EntityType   NVARCHAR(100) NULL,
        EntityId     NVARCHAR(128) NULL,
        RequestId    UNIQUEIDENTIFIER NULL,
        DetailsJson  NVARCHAR(MAX) NULL,
        SourceIp     VARCHAR(45) NULL,
        UserAgent    NVARCHAR(512) NULL,

        CONSTRAINT PK_AuditLogs PRIMARY KEY (AuditLogId),
        CONSTRAINT CK_AuditLogs_DetailsJson
            CHECK (DetailsJson IS NULL OR ISJSON(DetailsJson) = 1)
    );

    CREATE INDEX IX_AuditLogs_OccurredAtUtc
        ON dbo.AuditLogs (OccurredAtUtc DESC);

    CREATE INDEX IX_AuditLogs_Entity
        ON dbo.AuditLogs (EntityType, EntityId, OccurredAtUtc DESC);
END;
GO

-- Confirm the table exists. Run explicitly in SSMS after the create script.
SELECT TABLE_SCHEMA, TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_SCHEMA = N'dbo' AND TABLE_NAME = N'AuditLogs';
GO
