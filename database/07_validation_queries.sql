-- ============================================================================
-- Script: 07_validation_queries.sql
-- Purpose: Post-load reconciliation, data quality verification, and sample
--          analytical queries demonstrating core SQL skills.
-- ============================================================================

USE EnterpriseSalesDW;
GO

-- 1. Row counts across Staging, Warehouse, and Audit tables
SELECT 'staging.StgCustomers'   AS TableName, COUNT(*) AS RecordCount FROM staging.StgCustomers
UNION ALL
SELECT 'staging.StgProducts',               COUNT(*) FROM staging.StgProducts
UNION ALL
SELECT 'staging.StgStores',                 COUNT(*) FROM staging.StgStores
UNION ALL
SELECT 'staging.StgSales',                  COUNT(*) FROM staging.StgSales
UNION ALL
SELECT 'warehouse.DimCustomer',             COUNT(*) FROM warehouse.DimCustomer
UNION ALL
SELECT 'warehouse.DimProduct',              COUNT(*) FROM warehouse.DimProduct
UNION ALL
SELECT 'warehouse.DimStore',                COUNT(*) FROM warehouse.DimStore
UNION ALL
SELECT 'warehouse.DimDate',                 COUNT(*) FROM warehouse.DimDate
UNION ALL
SELECT 'warehouse.FactSales',               COUNT(*) FROM warehouse.FactSales
UNION ALL
SELECT 'audit.PipelineExecution',           COUNT(*) FROM audit.PipelineExecution;
GO

-- 2. Reconciliation: Latest pipeline audit log vs FactSales count
SELECT TOP 5
    pe.ExecutionID,
    pe.PipelineName,
    pe.ExecutionDate,
    pe.SourceRecordCount,
    pe.LoadedRecordCount,
    pe.RejectedRecordCount,
    pe.DuplicateRecordCount,
    pe.Status,
    (SELECT COUNT(*) FROM warehouse.FactSales) AS CurrentFactSalesCount
FROM audit.PipelineExecution pe
ORDER BY pe.ExecutionID DESC;
GO

-- 3. Integrity check: Verify zero orphan keys and zero invalid financial metrics
SELECT
    SUM(CASE WHEN Quantity <= 0 THEN 1 ELSE 0 END) AS InvalidQuantityRows,
    SUM(CASE WHEN UnitPrice <= 0 THEN 1 ELSE 0 END) AS InvalidUnitPriceRows,
    SUM(CASE WHEN Discount < 0 THEN 1 ELSE 0 END) AS NegativeDiscountRows,
    SUM(CASE WHEN ABS(Revenue - (Quantity * UnitPrice - Discount)) > 0.02 THEN 1 ELSE 0 END) AS RevenueMismatchRows,
    SUM(CASE WHEN ABS(Profit - (Revenue - Cost)) > 0.02 THEN 1 ELSE 0 END) AS ProfitMismatchRows
FROM warehouse.FactSales;
GO

-- 4. Duplicate check on FactSales natural grain (OrderID, LineNumber)
SELECT
    OrderID,
    LineNumber,
    COUNT(*) AS OccurrenceCount
FROM warehouse.FactSales
GROUP BY OrderID, LineNumber
HAVING COUNT(*) > 1;
GO

-- 5. Analytical SQL showcase: Top 10 Products by Revenue using CTE + Window Rank
WITH ProductStats AS (
    SELECT
        dp.ProductID,
        dp.ProductName,
        dp.Category,
        COUNT(DISTINCT fs.OrderID) AS OrderCount,
        SUM(fs.Quantity)           AS UnitsSold,
        SUM(fs.Revenue)            AS TotalRevenue,
        SUM(fs.Profit)             AS TotalProfit
    FROM warehouse.FactSales fs
    INNER JOIN warehouse.DimProduct dp ON fs.ProductKey = dp.ProductKey
    WHERE fs.Quantity > 0
    GROUP BY dp.ProductID, dp.ProductName, dp.Category
)
SELECT TOP 10
    RANK() OVER (ORDER BY TotalRevenue DESC) AS RevenueRank,
    ProductID,
    ProductName,
    Category,
    OrderCount,
    UnitsSold,
    TotalRevenue,
    TotalProfit,
    CASE
        WHEN TotalRevenue > 0 THEN CAST((TotalProfit / TotalRevenue) * 100.0 AS DECIMAL(6,2))
        ELSE 0.00
    END AS MarginPct
FROM ProductStats
ORDER BY TotalRevenue DESC;
GO

-- 6. Category & Region Revenue Summary
SELECT
    ds.Region,
    dp.Category,
    COUNT(DISTINCT fs.OrderID) AS Orders,
    SUM(fs.Revenue)            AS TotalRevenue,
    SUM(fs.Profit)             AS TotalProfit,
    CAST(SUM(fs.Revenue) / NULLIF(COUNT(DISTINCT fs.OrderID), 0) AS DECIMAL(12,2)) AS AvgOrderValue
FROM warehouse.FactSales fs
INNER JOIN warehouse.DimStore   ds ON fs.StoreKey   = ds.StoreKey
INNER JOIN warehouse.DimProduct dp ON fs.ProductKey = dp.ProductKey
GROUP BY ds.Region, dp.Category
ORDER BY ds.Region, TotalRevenue DESC;
GO

-- 7. Data Quality Summary view check
SELECT *
FROM reporting.vw_DataQualitySummary
ORDER BY CheckID;
GO
