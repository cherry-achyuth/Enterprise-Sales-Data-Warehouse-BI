-- ============================================================================
-- Script: 05_create_staging_tables.sql
-- Purpose: Create staging tables for ETL landing & validation and audit tables
--          for pipeline execution history and data-quality reporting.
-- ============================================================================

USE EnterpriseSalesDW;
GO

-- Staging tables (truncated and reloaded on each ETL run)
IF OBJECT_ID(N'staging.StgCustomers', N'U') IS NULL
BEGIN
    CREATE TABLE staging.StgCustomers (
        CustomerID   VARCHAR(20)   NOT NULL,
        CustomerName NVARCHAR(120) NOT NULL,
        Email        NVARCHAR(150) NULL,
        Segment      NVARCHAR(50)  NOT NULL,
        City         NVARCHAR(80)  NOT NULL,
        State        NVARCHAR(80)  NOT NULL,
        Region       NVARCHAR(50)  NOT NULL,
        JoinDate     DATE          NULL,
        StagedAt     DATETIME2(0)  NOT NULL CONSTRAINT DF_StgCustomers_StagedAt DEFAULT SYSUTCDATETIME()
    );
END
GO

IF OBJECT_ID(N'staging.StgProducts', N'U') IS NULL
BEGIN
    CREATE TABLE staging.StgProducts (
        ProductID    VARCHAR(20)   NOT NULL,
        ProductName  NVARCHAR(150) NOT NULL,
        Category     NVARCHAR(80)  NOT NULL,
        SubCategory  NVARCHAR(80)  NOT NULL,
        Brand        NVARCHAR(80)  NOT NULL,
        UnitCost     DECIMAL(12,2) NOT NULL,
        ListPrice    DECIMAL(12,2) NOT NULL,
        StagedAt     DATETIME2(0)  NOT NULL CONSTRAINT DF_StgProducts_StagedAt DEFAULT SYSUTCDATETIME()
    );
END
GO

IF OBJECT_ID(N'staging.StgStores', N'U') IS NULL
BEGIN
    CREATE TABLE staging.StgStores (
        StoreID      VARCHAR(20)   NOT NULL,
        StoreName    NVARCHAR(120) NOT NULL,
        StoreType    NVARCHAR(50)  NOT NULL,
        City         NVARCHAR(80)  NOT NULL,
        State        NVARCHAR(80)  NOT NULL,
        Region       NVARCHAR(50)  NOT NULL,
        OpenDate     DATE          NULL,
        StagedAt     DATETIME2(0)  NOT NULL CONSTRAINT DF_StgStores_StagedAt DEFAULT SYSUTCDATETIME()
    );
END
GO

IF OBJECT_ID(N'staging.StgSales', N'U') IS NULL
BEGIN
    CREATE TABLE staging.StgSales (
        OrderID      VARCHAR(30)   NOT NULL,
        LineNumber   INT           NOT NULL,
        OrderDate    DATE          NOT NULL,
        CustomerID   VARCHAR(20)   NOT NULL,
        ProductID    VARCHAR(20)   NOT NULL,
        StoreID      VARCHAR(20)   NOT NULL,
        Quantity     INT           NOT NULL,
        UnitPrice    DECIMAL(12,2) NOT NULL,
        Discount     DECIMAL(12,2) NOT NULL,
        Revenue      DECIMAL(14,2) NOT NULL,
        Cost         DECIMAL(14,2) NOT NULL,
        Profit       DECIMAL(14,2) NOT NULL,
        StagedAt     DATETIME2(0)  NOT NULL CONSTRAINT DF_StgSales_StagedAt DEFAULT SYSUTCDATETIME()
    );
END
GO

-- Audit table 1: Pipeline execution log
IF OBJECT_ID(N'audit.PipelineExecution', N'U') IS NULL
BEGIN
    CREATE TABLE audit.PipelineExecution (
        ExecutionID         INT IDENTITY(1,1) NOT NULL,
        PipelineName        NVARCHAR(100)     NOT NULL,
        ExecutionDate       DATETIME2(0)      NOT NULL CONSTRAINT DF_PipelineExecution_Date DEFAULT SYSUTCDATETIME(),
        SourceRecordCount   INT               NOT NULL,
        LoadedRecordCount   INT               NOT NULL,
        RejectedRecordCount INT               NOT NULL,
        DuplicateRecordCount INT              NOT NULL CONSTRAINT DF_PipelineExecution_Dup DEFAULT (0),
        Status              VARCHAR(20)       NOT NULL,
        ErrorMessage        NVARCHAR(1000)    NULL,
        CONSTRAINT PK_PipelineExecution PRIMARY KEY CLUSTERED (ExecutionID)
    );
END
GO

-- Audit table 2: Detailed data quality validation summary per run
IF OBJECT_ID(N'audit.DataQualityCheck', N'U') IS NULL
BEGIN
    CREATE TABLE audit.DataQualityCheck (
        CheckID             INT IDENTITY(1,1) NOT NULL,
        ExecutionID         INT               NOT NULL,
        ValidationName      NVARCHAR(120)     NOT NULL,
        TableName           NVARCHAR(80)      NOT NULL,
        TotalRecordsChecked INT               NOT NULL,
        FailedRecords       INT               NOT NULL,
        ValidationStatus    VARCHAR(20)       NOT NULL,
        CheckedAt           DATETIME2(0)      NOT NULL CONSTRAINT DF_DataQualityCheck_CheckedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_DataQualityCheck PRIMARY KEY CLUSTERED (CheckID),
        CONSTRAINT FK_DataQualityCheck_Execution FOREIGN KEY (ExecutionID) REFERENCES audit.PipelineExecution (ExecutionID)
    );
END
GO
