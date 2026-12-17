-- ============================================================================
-- Script: 02_create_schemas.sql
-- Purpose: Create logical schemas to separate ETL stages:
--          - staging   : Raw/cleaned landing tables for ETL validation
--          - warehouse : Star Schema dimension and fact tables
--          - reporting : Reusable BI views for Power BI and Excel
--          - audit     : ETL execution logs and data-quality check results
-- ============================================================================

USE EnterpriseSalesDW;
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'staging')
    EXEC(N'CREATE SCHEMA staging');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'warehouse')
    EXEC(N'CREATE SCHEMA warehouse');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'reporting')
    EXEC(N'CREATE SCHEMA reporting');
GO

IF NOT EXISTS (SELECT 1 FROM sys.schemas WHERE name = N'audit')
    EXEC(N'CREATE SCHEMA audit');
GO
