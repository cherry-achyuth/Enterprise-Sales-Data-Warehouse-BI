-- ============================================================================
-- Script: 04_create_fact_table.sql
-- Purpose: Create the central Star Schema Fact table (warehouse.FactSales).
-- Grain:   One row per sales transaction line item (OrderID + LineNumber).
-- ============================================================================

USE EnterpriseSalesDW;
GO

IF OBJECT_ID(N'warehouse.FactSales', N'U') IS NULL
BEGIN
    CREATE TABLE warehouse.FactSales (
        SalesKey     BIGINT IDENTITY(1,1) NOT NULL,
        OrderID      VARCHAR(30)          NOT NULL,
        LineNumber   INT                  NOT NULL CONSTRAINT DF_FactSales_LineNumber DEFAULT (1),
        CustomerKey  INT                  NOT NULL,
        ProductKey   INT                  NOT NULL,
        StoreKey     INT                  NOT NULL,
        DateKey      INT                  NOT NULL,
        Quantity     INT                  NOT NULL,
        UnitPrice    DECIMAL(12,2)        NOT NULL,
        Discount     DECIMAL(12,2)        NOT NULL CONSTRAINT DF_FactSales_Discount DEFAULT (0.00),
        Revenue      DECIMAL(14,2)        NOT NULL,
        Cost         DECIMAL(14,2)        NOT NULL,
        Profit       DECIMAL(14,2)        NOT NULL,
        LoadedAt     DATETIME2(0)         NOT NULL CONSTRAINT DF_FactSales_LoadedAt DEFAULT SYSUTCDATETIME(),
        CONSTRAINT PK_FactSales PRIMARY KEY CLUSTERED (SalesKey),
        CONSTRAINT UQ_FactSales_OrderLine UNIQUE (OrderID, LineNumber),
        CONSTRAINT FK_FactSales_DimCustomer FOREIGN KEY (CustomerKey) REFERENCES warehouse.DimCustomer (CustomerKey),
        CONSTRAINT FK_FactSales_DimProduct  FOREIGN KEY (ProductKey)  REFERENCES warehouse.DimProduct  (ProductKey),
        CONSTRAINT FK_FactSales_DimStore    FOREIGN KEY (StoreKey)    REFERENCES warehouse.DimStore    (StoreKey),
        CONSTRAINT FK_FactSales_DimDate     FOREIGN KEY (DateKey)     REFERENCES warehouse.DimDate     (DateKey),
        CONSTRAINT CK_FactSales_Quantity    CHECK (Quantity > 0),
        CONSTRAINT CK_FactSales_UnitPrice   CHECK (UnitPrice > 0),
        CONSTRAINT CK_FactSales_Discount    CHECK (Discount >= 0)
    );
END
GO

-- Non-clustered indexes on foreign keys and business keys for Star Schema joins
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_FactSales_CustomerKey' AND object_id = OBJECT_ID(N'warehouse.FactSales'))
    CREATE NONCLUSTERED INDEX IX_FactSales_CustomerKey ON warehouse.FactSales (CustomerKey);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_FactSales_ProductKey' AND object_id = OBJECT_ID(N'warehouse.FactSales'))
    CREATE NONCLUSTERED INDEX IX_FactSales_ProductKey ON warehouse.FactSales (ProductKey);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_FactSales_StoreKey' AND object_id = OBJECT_ID(N'warehouse.FactSales'))
    CREATE NONCLUSTERED INDEX IX_FactSales_StoreKey ON warehouse.FactSales (StoreKey);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_FactSales_DateKey' AND object_id = OBJECT_ID(N'warehouse.FactSales'))
    CREATE NONCLUSTERED INDEX IX_FactSales_DateKey ON warehouse.FactSales (DateKey);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'IX_FactSales_OrderID' AND object_id = OBJECT_ID(N'warehouse.FactSales'))
    CREATE NONCLUSTERED INDEX IX_FactSales_OrderID ON warehouse.FactSales (OrderID);
GO
