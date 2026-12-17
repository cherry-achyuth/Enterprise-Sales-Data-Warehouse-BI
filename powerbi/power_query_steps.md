# Power Query Integration & Transformation Steps

This guide explains how to connect Power BI Desktop (and Excel Power Query) to `EnterpriseSalesDW` in SQL Server and prepare the reporting views for visualization.

---

## Step 1: Connect to SQL Server

1. Open **Power BI Desktop**.
2. Click **Get Data** -> **SQL Server** (or **Home -> SQL Server**).
3. Enter connection details:
   - **Server**: `localhost` (or your named instance, e.g., `DESKTOP-QOI577O` or `.\SQLEXPRESS`)
   - **Database**: `EnterpriseSalesDW`
   - **Data Connectivity mode**: **Import** (recommended for fast in-memory DAX performance)
4. Choose authentication:
   - **Windows** -> **Use my current credentials** (for local Windows Authentication)
   - Or **Database** -> enter SQL Server login credentials if using SQL Authentication.
5. If prompted about encryption on a local dev certificate, click **OK** to accept encrypted/unencrypted local fallback or ensure local certificate trust is enabled.

---

## Step 2: Select Reporting Views

In the **Navigator** window, expand `EnterpriseSalesDW` and select the `reporting` views:

- `reporting.vw_SalesSummary`
- `reporting.vw_ProductPerformance`
- `reporting.vw_RegionPerformance`
- `reporting.vw_DataQualitySummary`

Click **Transform Data** to open the **Power Query Editor**.

---

## Step 3: Apply Basic Transformations in Power Query

For each selected query:

1. **Rename Queries** to clean business-friendly names:
   - `reporting vw_SalesSummary` -> `SalesSummary`
   - `reporting vw_ProductPerformance` -> `ProductPerformance`
   - `reporting vw_RegionPerformance` -> `RegionPerformance`
   - `reporting vw_DataQualitySummary` -> `DataQualitySummary`
2. **Verify / Clean Text Columns** (on `SalesSummary`):
   - Select `Category`, `SubCategory`, `StoreRegion`, and `CustomerSegment` -> **Transform -> Format -> Trim** to ensure no trailing whitespace.
3. **Create a Sort Column Check**:
   - Confirm `MonthNumber` and `CalendarYear` are present so `MonthYear` (`YYYY-MM`) sorts chronologically via **Sort by Column**.
4. **Filter / Null Check** (on `DataQualitySummary`):
   - Ensure `ValidationName` is non-null (in case an execution had no rule rows).

---

## Step 4: Set Correct Data Types

Verify explicit data types in Power Query before loading (`Table.TransformColumnTypes`):

| Query | Column(s) | Power Query Type |
| :--- | :--- | :--- |
| `SalesSummary` | `SalesKey`, `LineNumber`, `DateKey`, `Quantity`, `CalendarYear`, `MonthNumber` | Whole Number (`Int64.Type`) |
| `SalesSummary` | `UnitPrice`, `Discount`, `Revenue`, `Cost`, `Profit` | Fixed Decimal Number / Currency (`Currency.Type`) |
| `SalesSummary` | `ProfitMarginPct` | Decimal Number (`type number`) |
| `SalesSummary` | `OrderDate` | Date (`type date`) |
| `SalesSummary` | `IsWeekend` | True/False (`type logical`) |
| `SalesSummary` | `OrderID`, `CustomerName`, `Category`, `StoreRegion`, etc. | Text (`type text`) |
| `DataQualitySummary` | `TotalSourceRecords`, `ValidLoadedRecords`, `RejectedRecords`, `DuplicateRecords`, `TotalRecordsChecked`, `FailedRecords`, `PassedRecords` | Whole Number (`Int64.Type`) |
| `DataQualitySummary` | `ExecutionDate` | Date/Time (`type datetime`) |

### Sample M Script (`SalesSummary`)

```powerquery
let
    Source = Sql.Database("localhost", "EnterpriseSalesDW"),
    reporting_vw_SalesSummary = Source{[Schema="reporting",Item="vw_SalesSummary"]}[Data],
    TrimmedText = Table.TransformColumns(
        reporting_vw_SalesSummary,
        {
            {"Category", Text.Trim, type text},
            {"SubCategory", Text.Trim, type text},
            {"StoreRegion", Text.Trim, type text}
        }
    ),
    TypedColumns = Table.TransformColumnTypes(
        TrimmedText,
        {
            {"OrderDate", type date},
            {"Quantity", Int64.Type},
            {"UnitPrice", Currency.Type},
            {"Discount", Currency.Type},
            {"Revenue", Currency.Type},
            {"Cost", Currency.Type},
            {"Profit", Currency.Type},
            {"ProfitMarginPct", type number}
        }
    )
in
    TypedColumns
```

---

## Step 5: Load Data into the Power BI Model

1. Click **Home -> Close & Apply** in the Power Query Editor.
2. In **Model View**:
   - Keep `SalesSummary` as the primary sales reporting table (or connect `ProductPerformance` via `ProductID` if needed, though `SalesSummary` already contains all Star Schema attributes cleanly without ambiguity).
   - Keep `DataQualitySummary` standalone for **Page 3: Data Quality Monitoring**.
3. In **Data View**:
   - Select `MonthYear` in `SalesSummary` -> **Column tools -> Sort by column -> MonthYear** (since `YYYY-MM` sorts alphabetically in chronological order) or create a numeric `YearMonthSort = CalendarYear * 100 + MonthNumber` column.
4. Create the DAX measures documented in `powerbi/dax_measures.md` and build the 3 dashboard pages from `powerbi/dashboard_design.md`.
