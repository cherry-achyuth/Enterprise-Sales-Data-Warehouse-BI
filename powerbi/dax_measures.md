# DAX Measures Documentation

All core business metrics are defined consistently across SQL Server views and Power BI DAX measures to prevent metric drift and avoid double counting.

## Core Business Measures (Table: `vw_SalesSummary`)

### 1. Total Revenue

```dax
Total Revenue =
SUM ( vw_SalesSummary[Revenue] )
```

- **Definition**: Sum of net line-item revenue (`Quantity * UnitPrice - Discount`).
- **Format**: Currency (`$#,##0.00`).

---

### 2. Total Profit

```dax
Total Profit =
SUM ( vw_SalesSummary[Profit] )
```

- **Definition**: Sum of net line-item profit (`Revenue - Cost`).
- **Format**: Currency (`$#,##0.00`).

---

### 3. Total Orders

```dax
Total Orders =
DISTINCTCOUNT ( vw_SalesSummary[OrderID] )
```

- **Definition**: Count of unique `OrderID` values.
- **Why `DISTINCTCOUNT`**: `FactSales` and `vw_SalesSummary` are at **order line-item** grain, meaning one order can have multiple rows. Using `COUNTROWS` would overcount orders; `DISTINCTCOUNT` ensures each order is counted once.
- **Format**: Whole Number (`#,##0`).

---

### 4. Average Order Value

```dax
Average Order Value =
DIVIDE ( [Total Revenue], [Total Orders], 0 )
```

- **Definition**: Mean revenue generated per distinct order (`Total Revenue / Total Orders`).
- **Why `DIVIDE`**: Safely handles divide-by-zero when filters return zero orders.
- **Format**: Currency (`$#,##0.00`).

---

### 5. Profit Margin

```dax
Profit Margin =
DIVIDE ( [Total Profit], [Total Revenue], 0 )
```

- **Definition**: Percentage of revenue retained as profit after product cost.
- **Format**: Percentage (`0.00%`).

---

### 6. Total Customers

```dax
Total Customers =
DISTINCTCOUNT ( vw_SalesSummary[CustomerID] )
```

- **Definition**: Count of distinct purchasing customers within the active filter context.
- **Format**: Whole Number (`#,##0`).

---

## Supporting Data Quality Measures (Table: `vw_DataQualitySummary`)

Used on **Page 3: Data Quality Monitoring** (note that `vw_DataQualitySummary` repeats execution header totals across each validation rule row, so `MAX` is used instead of `SUM` to avoid double counting):

```dax
DQ Total Source Records =
MAX ( vw_DataQualitySummary[TotalSourceRecords] )

DQ Valid Loaded Records =
MAX ( vw_DataQualitySummary[ValidLoadedRecords] )

DQ Rejected Records =
MAX ( vw_DataQualitySummary[RejectedRecords] )

DQ Duplicate Records =
MAX ( vw_DataQualitySummary[DuplicateRecords] )

DQ Rejection Rate =
DIVIDE ( [DQ Rejected Records], [DQ Total Source Records], 0 )
```
