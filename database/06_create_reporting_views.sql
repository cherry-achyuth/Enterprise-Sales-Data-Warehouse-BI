-- ============================================================================
-- Script: 06_create_reporting_views.sql
-- Purpose: Create reusable BI reporting views in the reporting schema.
-- Metrics:
--   Revenue             = Quantity * UnitPrice - Discount
--   Profit              = Revenue - Cost
--   OrderCount          = COUNT(DISTINCT OrderID)
--   AverageOrderValue   = Revenue / COUNT(DISTINCT OrderID)
-- Note: Views avoid double counting by preserving FactSales line-item grain
--       or aggregating directly from FactSales joined to 1-row dimensions.
-- ============================================================================

USE EnterpriseSalesDW;
GO

-- 1. vw_SalesSummary: Line-item denormalized sales dataset for Power BI / Excel
CREATE OR ALTER VIEW reporting.vw_SalesSummary
AS
SELECT
    fs.SalesKey,
    fs.OrderID,
    fs.LineNumber,
    dd.DateKey,
    dd.FullDate          AS OrderDate,
    dd.CalendarYear,
    dd.QuarterName,
    dd.MonthNumber,
    dd.MonthName,
    dd.MonthYear,
    dd.IsWeekend,
    dc.CustomerID,
    dc.CustomerName,
    dc.Segment           AS CustomerSegment,
    dc.Region            AS CustomerRegion,
    dp.ProductID,
    dp.ProductName,
    dp.Category,
    dp.SubCategory,
    dp.Brand,
    ds.StoreID,
    ds.StoreName,
    ds.StoreType,
    ds.City              AS StoreCity,
    ds.State             AS StoreState,
    ds.Region            AS StoreRegion,
    fs.Quantity,
    fs.UnitPrice,
    fs.Discount,
    fs.Revenue,
    fs.Cost,
    fs.Profit,
    CASE
        WHEN fs.Revenue > 0 THEN CAST((fs.Profit / fs.Revenue) * 100.0 AS DECIMAL(6,2))
        ELSE 0.00
    END                  AS ProfitMarginPct
FROM warehouse.FactSales fs
INNER JOIN warehouse.DimDate     dd ON fs.DateKey     = dd.DateKey
INNER JOIN warehouse.DimCustomer dc ON fs.CustomerKey = dc.CustomerKey
INNER JOIN warehouse.DimProduct  dp ON fs.ProductKey  = dp.ProductKey
INNER JOIN warehouse.DimStore    ds ON fs.StoreKey    = ds.StoreKey;
GO

-- 2. vw_MonthlySales: Monthly trend with MoM growth via CTE and LAG window function
CREATE OR ALTER VIEW reporting.vw_MonthlySales
AS
WITH MonthlyAgg AS (
    SELECT
        dd.CalendarYear,
        dd.MonthNumber,
        dd.MonthName,
        dd.MonthYear,
        COUNT(DISTINCT fs.OrderID) AS OrderCount,
        SUM(fs.Quantity)           AS TotalUnitsSold,
        SUM(fs.Revenue)            AS TotalRevenue,
        SUM(fs.Cost)               AS TotalCost,
        SUM(fs.Profit)             AS TotalProfit
    FROM warehouse.FactSales fs
    INNER JOIN warehouse.DimDate dd ON fs.DateKey = dd.DateKey
    GROUP BY
        dd.CalendarYear,
        dd.MonthNumber,
        dd.MonthName,
        dd.MonthYear
)
SELECT
    CalendarYear,
    MonthNumber,
    MonthName,
    MonthYear,
    OrderCount,
    TotalUnitsSold,
    TotalRevenue,
    TotalCost,
    TotalProfit,
    CAST(TotalRevenue / NULLIF(OrderCount, 0) AS DECIMAL(12,2)) AS AverageOrderValue,
    CAST(
        CASE WHEN TotalRevenue > 0 THEN (TotalProfit / TotalRevenue) * 100.0 ELSE 0 END
        AS DECIMAL(6,2)
    ) AS ProfitMarginPct,
    LAG(TotalRevenue) OVER (ORDER BY CalendarYear, MonthNumber) AS PrevMonthRevenue,
    SUM(TotalRevenue) OVER (
        PARTITION BY CalendarYear
        ORDER BY MonthNumber
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS YearToDateRevenue
FROM MonthlyAgg;
GO

-- 3. vw_ProductPerformance: Product-level sales, margin, and rank (includes unsold products via LEFT JOIN)
CREATE OR ALTER VIEW reporting.vw_ProductPerformance
AS
SELECT
    dp.ProductKey,
    dp.ProductID,
    dp.ProductName,
    dp.Category,
    dp.SubCategory,
    dp.Brand,
    dp.UnitCost,
    dp.ListPrice,
    COUNT(DISTINCT fs.OrderID)                     AS OrderCount,
    COALESCE(SUM(fs.Quantity), 0)                  AS UnitsSold,
    COALESCE(SUM(fs.Revenue), 0.00)                AS TotalRevenue,
    COALESCE(SUM(fs.Cost), 0.00)                   AS TotalCost,
    COALESCE(SUM(fs.Profit), 0.00)                 AS TotalProfit,
    CAST(
        CASE
            WHEN COALESCE(SUM(fs.Revenue), 0) > 0
            THEN (SUM(fs.Profit) / SUM(fs.Revenue)) * 100.0
            ELSE 0.00
        END AS DECIMAL(6,2)
    )                                              AS ProfitMarginPct,
    RANK() OVER (ORDER BY COALESCE(SUM(fs.Revenue), 0) DESC) AS RevenueRank,
    CASE
        WHEN COALESCE(SUM(fs.Revenue), 0) >= 25000 THEN 'High Performer'
        WHEN COALESCE(SUM(fs.Revenue), 0) >= 10000 THEN 'Moderate Performer'
        WHEN COALESCE(SUM(fs.Revenue), 0) > 0      THEN 'Low Performer'
        ELSE 'No Sales'
    END                                            AS PerformanceTier
FROM warehouse.DimProduct dp
LEFT JOIN warehouse.FactSales fs ON dp.ProductKey = fs.ProductKey
GROUP BY
    dp.ProductKey,
    dp.ProductID,
    dp.ProductName,
    dp.Category,
    dp.SubCategory,
    dp.Brand,
    dp.UnitCost,
    dp.ListPrice;
GO

-- 4. vw_RegionPerformance: Regional and store-level breakdown
CREATE OR ALTER VIEW reporting.vw_RegionPerformance
AS
SELECT
    ds.Region,
    ds.StoreKey,
    ds.StoreID,
    ds.StoreName,
    ds.StoreType,
    ds.City,
    ds.State,
    COUNT(DISTINCT fs.OrderID)  AS OrderCount,
    COUNT(DISTINCT fs.CustomerKey) AS UniqueCustomers,
    COALESCE(SUM(fs.Quantity), 0)  AS UnitsSold,
    COALESCE(SUM(fs.Revenue), 0.00) AS TotalRevenue,
    COALESCE(SUM(fs.Profit), 0.00)  AS TotalProfit,
    CAST(
        COALESCE(SUM(fs.Revenue), 0.00) / NULLIF(COUNT(DISTINCT fs.OrderID), 0)
        AS DECIMAL(12,2)
    ) AS AverageOrderValue,
    CAST(
        CASE
            WHEN COALESCE(SUM(fs.Revenue), 0) > 0
            THEN (SUM(fs.Profit) / SUM(fs.Revenue)) * 100.0
            ELSE 0.00
        END AS DECIMAL(6,2)
    ) AS ProfitMarginPct
FROM warehouse.DimStore ds
LEFT JOIN warehouse.FactSales fs ON ds.StoreKey = fs.StoreKey
GROUP BY
    ds.Region,
    ds.StoreKey,
    ds.StoreID,
    ds.StoreName,
    ds.StoreType,
    ds.City,
    ds.State;
GO

-- 5. vw_CustomerSales: Customer lifetime value & segmentation (includes non-purchasing customers via LEFT JOIN)
CREATE OR ALTER VIEW reporting.vw_CustomerSales
AS
SELECT
    dc.CustomerKey,
    dc.CustomerID,
    dc.CustomerName,
    dc.Segment,
    dc.City,
    dc.State,
    dc.Region,
    COUNT(DISTINCT fs.OrderID)      AS OrderCount,
    COALESCE(SUM(fs.Quantity), 0)   AS TotalUnitsPurchased,
    COALESCE(SUM(fs.Revenue), 0.00) AS TotalRevenue,
    COALESCE(SUM(fs.Profit), 0.00)  AS TotalProfit,
    CAST(
        COALESCE(SUM(fs.Revenue), 0.00) / NULLIF(COUNT(DISTINCT fs.OrderID), 0)
        AS DECIMAL(12,2)
    ) AS AverageOrderValue,
    MIN(dd.FullDate)                AS FirstOrderDate,
    MAX(dd.FullDate)                AS LastOrderDate,
    CASE
        WHEN COALESCE(SUM(fs.Revenue), 0) >= 5000 THEN 'VIP'
        WHEN COALESCE(SUM(fs.Revenue), 0) >= 1500 THEN 'Loyal'
        WHEN COALESCE(SUM(fs.Revenue), 0) > 0     THEN 'Standard'
        ELSE 'Inactive'
    END                             AS CustomerValueTier
FROM warehouse.DimCustomer dc
LEFT JOIN warehouse.FactSales fs ON dc.CustomerKey = fs.CustomerKey
LEFT JOIN warehouse.DimDate   dd ON fs.DateKey     = dd.DateKey
GROUP BY
    dc.CustomerKey,
    dc.CustomerID,
    dc.CustomerName,
    dc.Segment,
    dc.City,
    dc.State,
    dc.Region;
GO

-- 6. vw_DataQualitySummary: Combines latest pipeline run totals with rule-level DQ results
CREATE OR ALTER VIEW reporting.vw_DataQualitySummary
AS
WITH LatestExecution AS (
    SELECT TOP 1
        ExecutionID,
        PipelineName,
        ExecutionDate,
        SourceRecordCount,
        LoadedRecordCount,
        RejectedRecordCount,
        DuplicateRecordCount,
        Status
    FROM audit.PipelineExecution
    ORDER BY ExecutionDate DESC, ExecutionID DESC
)
SELECT
    le.ExecutionID,
    le.PipelineName,
    le.ExecutionDate,
    le.SourceRecordCount      AS TotalSourceRecords,
    le.LoadedRecordCount      AS ValidLoadedRecords,
    le.RejectedRecordCount    AS RejectedRecords,
    le.DuplicateRecordCount   AS DuplicateRecords,
    le.Status                 AS PipelineStatus,
    dqc.CheckID,
    dqc.ValidationName,
    dqc.TableName,
    dqc.TotalRecordsChecked,
    dqc.FailedRecords,
    (dqc.TotalRecordsChecked - dqc.FailedRecords) AS PassedRecords,
    dqc.ValidationStatus
FROM LatestExecution le
LEFT JOIN audit.DataQualityCheck dqc
    ON le.ExecutionID = dqc.ExecutionID;
GO
