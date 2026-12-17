# Power BI Dashboard Design

## Overview

The Power BI report connects directly to the `reporting` views in Microsoft SQL Server (`EnterpriseSalesDW`) and presents three focused analytical pages designed for business stakeholders and data operations teams.

- **Data Source**: SQL Server (`localhost`, Database `EnterpriseSalesDW`)
- **Primary Views Used**:
  - `reporting.vw_SalesSummary` (Page 1 & Page 2 core sales model)
  - `reporting.vw_MonthlySales` (Optional pre-aggregated trend verification)
  - `reporting.vw_ProductPerformance` (Page 2 product ranking & performance tiers)
  - `reporting.vw_RegionPerformance` (Page 2 store & regional breakdown)
  - `reporting.vw_DataQualitySummary` (Page 3 ETL monitoring & validation status)
- **Excel Integration**: The same `reporting` views can also be connected in Microsoft Excel via **Data -> Get Data -> From Database -> From SQL Server Database** for ad-hoc pivot tables.

---

## Page 1: Executive Sales Dashboard

**Purpose**: Give leadership a high-level snapshot of revenue, profitability, order volume, and regional/category mix.

### KPI Cards (Top Row)

| Card | DAX Measure | Format |
| :--- | :--- | :--- |
| **Total Revenue** | `[Total Revenue]` | Currency (`$#,##0`) |
| **Total Profit** | `[Total Profit]` | Currency (`$#,##0`) |
| **Total Orders** | `[Total Orders]` | Whole Number (`#,##0`) |
| **Average Order Value** | `[Average Order Value]` | Currency (`$#,##0.00`) |

### Visuals

1. **Monthly Revenue Trend** (*Line Chart*):
   - X-Axis: `MonthYear` (sorted chronologically by `CalendarYear`, `MonthNumber`)
   - Y-Axis: `[Total Revenue]` and `[Total Profit]`
2. **Revenue by Region** (*Clustered Bar Chart / Map*):
   - Axis: `StoreRegion`
   - Values: `[Total Revenue]`
3. **Revenue by Category** (*Donut / Clustered Bar Chart*):
   - Legend / Axis: `Category`
   - Values: `[Total Revenue]`
4. **Sales Overview** (*Matrix / Table*):
   - Rows: `Category`, `SubCategory`
   - Values: `[Total Orders]`, `Units Sold`, `[Total Revenue]`, `[Total Profit]`, `[Profit Margin]`
5. **Global Slicers**: `CalendarYear`, `StoreRegion`, `CustomerSegment`

---

## Page 2: Product and Regional Analysis

**Purpose**: Drill into product winners, margin performance, store execution, and regional comparisons.

### Visuals

1. **Top-Selling Products** (*Horizontal Bar Chart - Top N = 10*):
   - Axis: `ProductName`
   - Value: `[Total Revenue]` (Top 10 filter by `[Total Revenue]`)
   - Tooltip: `[Total Profit]`, `[Profit Margin]`, `Units Sold`
2. **Product Category Performance** (*Combo Line & Clustered Column Chart*):
   - X-Axis: `Category`
   - Column Value: `[Total Revenue]`
   - Line Value: `[Profit Margin]`
3. **Store Performance** (*Table with Conditional Formatting*):
   - Columns: `StoreName`, `StoreType`, `City`, `StoreRegion`, `[Total Orders]`, `[Total Revenue]`, `[Total Profit]`, `[Profit Margin]`
4. **Regional Revenue Comparison** (*Clustered Column Chart*):
   - X-Axis: `StoreRegion`
   - Legend: `Category`
   - Y-Axis: `[Total Revenue]`
5. **Profit Analysis** (*Scatter Chart*):
   - Details: `ProductName`
   - X-Axis: `[Total Revenue]`
   - Y-Axis: `[Total Profit]`
   - Legend: `Category`
   - Size: `SUM(Quantity)`

---

## Page 3: Data Quality Monitoring

**Purpose**: Provide operational visibility into ETL pipeline health, quarantined records, and rule-level validation checks from `reporting.vw_DataQualitySummary`.

### KPI Cards (Top Row)

| Card | Field / Measure | Description |
| :--- | :--- | :--- |
| **Total Records** | `[DQ Total Source Records]` | Total raw sales rows extracted from `sales.csv` |
| **Valid Records** | `[DQ Valid Loaded Records]` | Clean sales rows loaded into staging/warehouse |
| **Rejected Records** | `[DQ Rejected Records]` | Rows quarantined into `data/rejected/rejected_sales.csv` |
| **Duplicate Records** | `[DQ Duplicate Records]` | Exact/key duplicate sales rows removed |

### Visuals

1. **Data Validation Status** (*Table*):
   - Columns: `ValidationName`, `TableName`, `TotalRecordsChecked`, `FailedRecords`, `PassedRecords`, `ValidationStatus`
   - Conditional Formatting on `ValidationStatus`:
     - `PASS` -> Green
     - `WARN` -> Amber (source defects detected & safely quarantined)
     - `FAIL` -> Red
2. **Valid vs. Rejected Breakdown** (*Donut Chart*):
   - Categories: Valid Records vs. Rejected Records
3. **Failed Records by Validation Rule** (*Horizontal Bar Chart*):
   - Axis: `ValidationName`
   - Value: `FailedRecords`
4. **Latest Pipeline Run Banner** (*Card / Multi-Row Card*):
   - Fields: `PipelineName`, `ExecutionDate`, `PipelineStatus`, `ExecutionID`
