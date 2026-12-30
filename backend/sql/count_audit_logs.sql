-- Run manually in SSMS after selecting the VinnuOS database.
-- This only reads a count; it does not change data.
USE [VinnuOS];
GO

SELECT COUNT_BIG(*) AS AuditLogCount
FROM dbo.AuditLogs;
GO
