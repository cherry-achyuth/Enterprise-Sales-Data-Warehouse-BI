# Data Dictionary

## 1. Dataset Origin & Scope

- **Dataset Type**: **Synthetic Retail Sales Dataset** generated deterministically (`seed=42`) via `src/generate_data.py`.
- **Why Synthetic**: Ensures zero licensing restrictions, full reproducibility across environments, and controlled injection of realistic data-quality defects (duplicates, missing values, messy categories, negative quantities/prices, and orphan foreign keys) to demonstrate ETL cleansing and reconciliation.
- **Volume**:
  - **Customers**: 504 raw rows -> 500 unique clean customers
  - **Products**: 52 raw rows -> 50 unique clean products
  - **Stores**: 5 stores across 4 regions (`North`, `South`, `East`, `West`)
  - **Sales Transactions**: 15,045 raw line items spanning 15 months (`2025-01-01` to `2026-03-31`) -> 14,825 clean line items + 220 quarantined rejects

---

## 2. Warehouse Schema (`warehouse`)

### `warehouse.DimCustomer`

| Column | SQL Type | Nullable | Description |
| :--- | :--- | :--- | :--- |
| `CustomerKey` | `INT IDENTITY(1,1)` | NO | Surrogate primary key |
| `CustomerID` | `VARCHAR(20)` | NO | Unique business key (e.g., `CUST-0001`) |
| `CustomerName` | `NVARCHAR(120)` | NO | Customer full name |
| `Email` | `NVARCHAR(150)` | YES | Contact email (imputed if blank) |
| `Segment` | `NVARCHAR(50)` | NO | `Consumer`, `Corporate`, or `Home Office` |
| `City` | `NVARCHAR(80)` | NO | Customer city |
| `State` | `NVARCHAR(80)` | NO | Customer state |
| `Region` | `NVARCHAR(50)` | NO | Geographic region (`North`, `South`, `East`, `West`) |
| `JoinDate` | `DATE` | YES | Customer registration date |
| `CreatedAt` | `DATETIME2(0)` | NO | Warehouse load timestamp (UTC) |

### `warehouse.DimProduct`

| Column | SQL Type | Nullable | Description |
| :--- | :--- | :--- | :--- |
| `ProductKey` | `INT IDENTITY(1,1)` | NO | Surrogate primary key |
| `ProductID` | `VARCHAR(20)` | NO | Unique business key (e.g., `PROD-0001`) |
| `ProductName` | `NVARCHAR(150)` | NO | Brand + product title |
| `Category` | `NVARCHAR(80)` | NO | Standardized category (`Electronics`, `Furniture`, `Office Supplies`, `Apparel`) |
| `SubCategory` | `NVARCHAR(80)` | NO | Product subcategory |
| `Brand` | `NVARCHAR(80)` | NO | Manufacturer/brand name |
| `UnitCost` | `DECIMAL(12,2)` | NO | Unit wholesale cost (`>= 0`) |
| `ListPrice` | `DECIMAL(12,2)` | NO | Standard retail unit price (`> 0`) |
| `CreatedAt` | `DATETIME2(0)` | NO | Warehouse load timestamp (UTC) |

### `warehouse.DimStore`

| Column | SQL Type | Nullable | Description |
| :--- | :--- | :--- | :--- |
| `StoreKey` | `INT IDENTITY(1,1)` | NO | Surrogate primary key |
| `StoreID` | `VARCHAR(20)` | NO | Unique business key (e.g., `STR-001`) |
| `StoreName` | `NVARCHAR(120)` | NO | Store display name |
| `StoreType` | `NVARCHAR(50)` | NO | `Flagship`, `Superstore`, `Express`, or `Standard` |
| `City` | `NVARCHAR(80)` | NO | Store city |
| `State` | `NVARCHAR(80)` | NO | Store state |
| `Region` | `NVARCHAR(50)` | NO | Geographic region |
| `OpenDate` | `DATE` | YES | Store opening date |
| `CreatedAt` | `DATETIME2(0)` | NO | Warehouse load timestamp (UTC) |

### `warehouse.DimDate`

| Column | SQL Type | Nullable | Description |
| :--- | :--- | :--- | :--- |
| `DateKey` | `INT` | NO | Primary key in `YYYYMMDD` format (e.g., `20250115`) |
| `FullDate` | `DATE` | NO | Calendar date (unique) |
| `DayOfMonth` | `TINYINT` | NO | Day of month (`1..31`) |
| `DayName` | `VARCHAR(15)` | NO | Weekday name (`Monday..Sunday`) |
| `MonthNumber` | `TINYINT` | NO | Month number (`1..12`) |
| `MonthName` | `VARCHAR(15)` | NO | Month name (`January..December`) |
| `MonthYear` | `CHAR(7)` | NO | Sortable `YYYY-MM` label |
| `QuarterNumber` | `TINYINT` | NO | Calendar quarter (`1..4`) |
| `QuarterName` | `VARCHAR(6)` | NO | Quarter label (`Q1..Q4`) |
| `CalendarYear` | `SMALLINT` | NO | 4-digit year |
| `IsWeekend` | `BIT` | NO | `1` for Saturday/Sunday, else `0` |

### `warehouse.FactSales`

| Column | SQL Type | Nullable | Description |
| :--- | :--- | :--- | :--- |
| `SalesKey` | `BIGINT IDENTITY(1,1)` | NO | Surrogate primary key |
| `OrderID` | `VARCHAR(30)` | NO | Order identifier (shared across lines of same order) |
| `LineNumber` | `INT` | NO | Line number within an order (`UQ_FactSales_OrderLine`) |
| `CustomerKey` | `INT` | NO | FK -> `warehouse.DimCustomer(CustomerKey)` |
| `ProductKey` | `INT` | NO | FK -> `warehouse.DimProduct(ProductKey)` |
| `StoreKey` | `INT` | NO | FK -> `warehouse.DimStore(StoreKey)` |
| `DateKey` | `INT` | NO | FK -> `warehouse.DimDate(DateKey)` |
| `Quantity` | `INT` | NO | Units sold (`> 0`) |
| `UnitPrice` | `DECIMAL(12,2)` | NO | Selling price per unit (`> 0`) |
| `Discount` | `DECIMAL(12,2)` | NO | Line-item discount amount (`>= 0`) |
| `Revenue` | `DECIMAL(14,2)` | NO | Net revenue: `Quantity * UnitPrice - Discount` |
| `Cost` | `DECIMAL(14,2)` | NO | Total cost: `Quantity * DimProduct.UnitCost` |
| `Profit` | `DECIMAL(14,2)` | NO | Net profit: `Revenue - Cost` |
| `LoadedAt` | `DATETIME2(0)` | NO | Warehouse load timestamp (UTC) |

---

## 3. Audit Schema (`audit`)

### `audit.PipelineExecution`

Tracks every ETL execution with `ExecutionID`, `PipelineName`, `ExecutionDate`, `SourceRecordCount`, `LoadedRecordCount`, `RejectedRecordCount`, `DuplicateRecordCount`, `Status` (`SUCCESS`/`FAILED`), and `ErrorMessage`.

### `audit.DataQualityCheck`

Stores rule-level validation results per `ExecutionID`: `ValidationName`, `TableName`, `TotalRecordsChecked`, `FailedRecords`, `ValidationStatus` (`PASS`/`WARN`/`FAIL`), and `CheckedAt`.

---

## 4. Reporting Views (`reporting`)

- `reporting.vw_SalesSummary`: Denormalized line-item sales dataset joining FactSales to all four dimensions.
- `reporting.vw_MonthlySales`: Monthly revenue, orders, AOV, margin %, prior-month revenue (`LAG`), and YTD revenue.
- `reporting.vw_ProductPerformance`: Product ranking, margin %, and tier (`High/Moderate/Low Performer`, `No Sales`).
- `reporting.vw_RegionPerformance`: Store and regional revenue, unique customers, AOV, and profit margin.
- `reporting.vw_CustomerSales`: Customer order count, spend, AOV, first/last purchase date, and value tier (`VIP/Loyal/Standard/Inactive`).
- `reporting.vw_DataQualitySummary`: Latest pipeline run reconciliation and validation rule summary for Power BI Page 3.
