-- ============================================================================
-- Script: 03_create_dimensions.sql
-- Purpose: Create Star Schema Dimension tables in the warehouse schema.
-- Notes:
--   - Simple Type-1 overwrite dimensions (no complex SCD Type-2 history).
--   - DimCustomer, DimProduct, and DimStore use IDENTITY surrogate keys.
--   - DimDate uses YYYYMMDD integer DateKey for readable date partitioning.
-- ============================================================================

USE EnterpriseSalesDW;
GO

-- 1. DimCustomer: Describes who bought the product
IF OBJECT_ID(N'warehouse.DimCustomer', N'U') IS NULL
BEGIN
    CREATE TABLE warehouse.DimCustomer (
        CustomerKey   INT IDENTITY(1,1) NOT NULL,
        CustomerID    VARCHAR(20)       NOT NULL,
        CustomerName  NVARCHAR(120)     NOT NULL,
        Email         NVARCHAR(150)     NULL,
        Segment       NVARCHAR(50)      NOT NULL,
        City          NVARCHAR(80)      NOT NULL,
        State         NVARCHAR(80)      NOT NULL,
        Region        NVARCHAR(50)      NOT NULL,
        JoinDate      DATE              NULL,
        CreatedAt     DATETIME2(0)      NOT NULL CONSTRAINT DF_DimCustomer_CreatedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_DimCustomer PRIMARY KEY CLUSTERED (CustomerKey),
        CONSTRAINT UQ_DimCustomer_CustomerID UNIQUE (CustomerID)
    );
END
GO

-- 2. DimProduct: Describes what was sold
IF OBJECT_ID(N'warehouse.DimProduct', N'U') IS NULL
BEGIN
    CREATE TABLE warehouse.DimProduct (
        ProductKey    INT IDENTITY(1,1) NOT NULL,
        ProductID     VARCHAR(20)       NOT NULL,
        ProductName   NVARCHAR(150)     NOT NULL,
        Category      NVARCHAR(80)      NOT NULL,
        SubCategory   NVARCHAR(80)      NOT NULL,
        Brand         NVARCHAR(80)      NOT NULL,
        UnitCost      DECIMAL(12,2)     NOT NULL,
        ListPrice     DECIMAL(12,2)     NOT NULL,
        CreatedAt     DATETIME2(0)      NOT NULL CONSTRAINT DF_DimProduct_CreatedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_DimProduct PRIMARY KEY CLUSTERED (ProductKey),
        CONSTRAINT UQ_DimProduct_ProductID UNIQUE (ProductID),
        CONSTRAINT CK_DimProduct_Prices CHECK (UnitCost >= 0 AND ListPrice > 0)
    );
END
GO

-- 3. DimStore: Describes where the transaction took place
IF OBJECT_ID(N'warehouse.DimStore', N'U') IS NULL
BEGIN
    CREATE TABLE warehouse.DimStore (
        StoreKey      INT IDENTITY(1,1) NOT NULL,
        StoreID       VARCHAR(20)       NOT NULL,
        StoreName     NVARCHAR(120)     NOT NULL,
        StoreType     NVARCHAR(50)      NOT NULL,
        City          NVARCHAR(80)      NOT NULL,
        State         NVARCHAR(80)      NOT NULL,
        Region        NVARCHAR(50)      NOT NULL,
        OpenDate      DATE              NULL,
        CreatedAt     DATETIME2(0)      NOT NULL CONSTRAINT DF_DimStore_CreatedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_DimStore PRIMARY KEY CLUSTERED (StoreKey),
        CONSTRAINT UQ_DimStore_StoreID UNIQUE (StoreID)
    );
END
GO

-- 4. DimDate: Calendar dimension for consistent time-series analysis
IF OBJECT_ID(N'warehouse.DimDate', N'U') IS NULL
BEGIN
    CREATE TABLE warehouse.DimDate (
        DateKey       INT          NOT NULL, -- Format: YYYYMMDD
        FullDate      DATE         NOT NULL,
        DayOfMonth    TINYINT      NOT NULL,
        DayName       VARCHAR(15)  NOT NULL,
        MonthNumber   TINYINT      NOT NULL,
        MonthName     VARCHAR(15)  NOT NULL,
        MonthYear     CHAR(7)      NOT NULL, -- Format: YYYY-MM
        QuarterNumber TINYINT      NOT NULL,
        QuarterName   VARCHAR(6)   NOT NULL, -- Format: Q1..Q4
        CalendarYear  SMALLINT     NOT NULL,
        IsWeekend     BIT          NOT NULL,
        CONSTRAINT PK_DimDate PRIMARY KEY CLUSTERED (DateKey),
        CONSTRAINT UQ_DimDate_FullDate UNIQUE (FullDate)
    );
END
GO

-- Helpful indexes for filtering and slicing in BI queries
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_DimCustomer_Region' AND object_id = OBJECT_ID(N'warehouse.DimCustomer'))
    CREATE NONCLUSTERED INDEX IX_DimCustomer_Region ON warehouse.DimCustomer (Region, Segment);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_DimProduct_Category' AND object_id = OBJECT_ID(N'warehouse.DimProduct'))
    CREATE NONCLUSTERED INDEX IX_DimProduct_Category ON warehouse.DimProduct (Category, SubCategory);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_DimStore_Region' AND object_id = OBJECT_ID(N'warehouse.DimStore'))
    CREATE NONCLUSTERED INDEX IX_DimStore_Region ON warehouse.DimStore (Region);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_DimDate_YearMonth' AND object_id = OBJECT_ID(N'warehouse.DimDate'))
    CREATE NONCLUSTERED INDEX IX_DimDate_YearMonth ON warehouse.DimDate (CalendarYear, MonthNumber);
GO
