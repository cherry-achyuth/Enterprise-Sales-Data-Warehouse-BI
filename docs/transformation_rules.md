# Transformation Rules & Business Metrics

## 1. Cleaning & Standardization Rules

### Customers (`transform_customers`)
1. Trim leading/trailing whitespace on all text columns; convert blank strings to NULL.
2. Reject rows missing `CustomerID` or `CustomerName` to `data/rejected/rejected_customers.csv`.
3. Deduplicate on `CustomerID` (keep first occurrence; quarantine duplicates).
4. Impute optional missing attributes:
   - `Email` -> `unknown@retailmail.com`
   - `Segment` -> `Consumer`
   - `City` / `State` -> `Unknown`
   - `Region` -> `Unassigned`
5. Parse `JoinDate` as `DATE`.

### Products (`transform_products`)
1. Trim whitespace and reject rows missing `ProductID` or `ProductName`.
2. Deduplicate on `ProductID` (keep first occurrence; quarantine duplicates).
3. Standardize `Category` using `CATEGORY_MAPPING`:
   - `electronics`, `elec`, `elec.` -> `Electronics`
   - `furniture`, `furn`, `furn.` -> `Furniture`
   - `office supplies`, `office-supplies`, `office  supplies` -> `Office Supplies`
   - `apparel`, `apparel & wear` -> `Apparel`
4. Validate `UnitCost >= 0` and `ListPrice > 0`; quarantine invalid rows.

### Stores (`transform_stores`)
1. Trim whitespace, drop missing `StoreID`/`StoreName`, deduplicate on `StoreID`, and parse `OpenDate`.

### Sales Transactions (`transform_sales`)
1. Trim text identifiers (`OrderID`, `CustomerID`, `ProductID`, `StoreID`).
2. Parse numeric fields (`LineNumber`, `Quantity`, `UnitPrice`, `Discount`, defaulting blank `Discount` to `0.00`).
3. Parse `OrderDate`; reject blank or unparseable dates (e.g., `2025-13-45`).
4. Reject rows with missing required fields (`OrderID`, `LineNumber`, `OrderDate`, `CustomerID`, `ProductID`, `StoreID`, `Quantity`, `UnitPrice`).
5. Reject rows with `Quantity <= 0`, `UnitPrice <= 0`, or `Discount < 0`.
6. Enforce referential integrity against cleaned `CustomerID`, `ProductID`, and `StoreID` sets.
7. Deduplicate exact rows and duplicate `(OrderID, LineNumber)` natural keys (quarantined with `"Duplicate record"`).
8. Enrich `UnitCost` from `clean_products` and compute `Revenue`, `Cost`, and `Profit`.
9. Reject rows where excessive discount results in `Revenue <= 0`.
10. Persist all rejected rows with explicit `RejectionReason` to `data/rejected/rejected_sales.csv`.

---

## 2. Standard Business Metric Definitions

| Metric | Formula | SQL / DAX Implementation Notes |
| :--- | :--- | :--- |
| **Revenue** | `Quantity × UnitPrice − Discount` | Stored per line item in `FactSales.Revenue`; aggregated with `SUM(Revenue)`. |
| **Cost** | `Quantity × UnitCost` | Derived using `DimProduct.UnitCost` at load time; stored in `FactSales.Cost`. |
| **Profit** | `Revenue − Cost` | Stored per line item in `FactSales.Profit`; aggregated with `SUM(Profit)`. |
| **Profit Margin** | `Profit / Revenue` | Uses `NULLIF(..., 0)` in SQL and `DIVIDE(..., ..., 0)` in DAX. |
| **Order Count** | `Count of distinct OrderID` | Always `COUNT(DISTINCT OrderID)` / `DISTINCTCOUNT(OrderID)` to prevent line-item double counting. |
| **Average Order Value (AOV)** | `Revenue / Distinct Order Count` | Computed as `SUM(Revenue) / NULLIF(COUNT(DISTINCT OrderID), 0)`. |
