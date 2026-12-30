-- Run manually in SSMS after selecting the VinnuOS database.
-- This only reads rows; it does not create or change data.
USE [VinnuOS];
GO

SELECT TOP (1000)
    AuditLogId,
    OccurredAtUtc,
    ActorId,
    ActionName,
    EntityType,
    EntityId,
    RequestId,
    DetailsJson,
    SourceIp,
    UserAgent
FROM dbo.AuditLogs
ORDER BY OccurredAtUtc DESC, AuditLogId DESC;
GO
