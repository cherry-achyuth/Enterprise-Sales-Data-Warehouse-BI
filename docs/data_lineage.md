# Data Lineage

This document traces every dataset from raw CSV extraction through Python transformation, SQL Server staging, Star Schema warehouse tables, and BI reporting views.

## High-Level Lineage Flow

| Stage | Artifact / Object | Produced By | Consumed By |
| :--- | :--- | :--- | :--- |
| **1. Source** | `data/raw/customers.csv`, `products.csv`, `stores.csv`, `sales.csv` | Source system / `src/generate_data.py` | `src/extract.py` |
| **2. Processed** | `data/processed/clean_*.csv`, `data_quality_report.csv` | `src/transform.py`, `src/data_quality.py` | `src/load.py` / audit review |
| **3. Rejected** | `data/rejected/rejected_sales.csv`, `rejected_customers.csv`, `rejected_products.csv` | `src/transform.py` | Data stewardship / root-cause fix |
| **4. Staging** | `staging.StgCustomers`, `StgProducts`, `StgStores`, `StgSales` | `src/load.py` | `warehouse` MERGE / INSERT queries |
| **5. Warehouse** | `warehouse.DimCustomer`, `DimProduct`, `DimStore`, `DimDate`, `FactSales` | `src/load.py` | `reporting.vw_*` views |
| **6. Audit** | `audit.PipelineExecution`, `audit.DataQualityCheck` | `src/load.py` | `reporting.vw_DataQualitySummary` |
| **7. BI Layer** | `reporting.vw_SalesSummary`, `vw_MonthlySales`, `vw_ProductPerformance`, `vw_RegionPerformance`, `vw_CustomerSales`, `vw_DataQualitySummary` | `database/06_create_reporting_views.sql` | Power BI Desktop & Excel |

---

## Column-Level Lineage (Key Measures)

| Target Column | Target Table | Derivation / Source Lineage |
| :--- | :--- | :--- |
| `Category` | `warehouse.DimProduct` | `products.csv[Category]` -> whitespace normalized & mapped via `CATEGORY_MAPPING` in `src/transform.py` -> `staging.StgProducts` -> `DimProduct` |
| `CustomerKey` | `warehouse.FactSales` | `sales.csv[CustomerID]` -> validated against `clean_customers` -> joined to `warehouse.DimCustomer.CustomerID` during SQL load |
| `ProductKey` | `warehouse.FactSales` | `sales.csv[ProductID]` -> validated against `clean_products` -> joined to `warehouse.DimProduct.ProductID` during SQL load |
| `StoreKey` | `warehouse.FactSales` | `sales.csv[StoreID]` -> validated against `clean_stores` -> joined to `warehouse.DimStore.StoreID` during SQL load |
| `DateKey` | `warehouse.FactSales` | `sales.csv[OrderDate]` -> parsed to `DATE` -> joined to `warehouse.DimDate.FullDate` (`YYYYMMDD`) |
| `Revenue` | `warehouse.FactSales` | `ROUND(Quantity * UnitPrice - Discount, 2)` computed in `src/transform.py` and verified in `src/data_quality.py` |
| `Cost` | `warehouse.FactSales` | `ROUND(Quantity * DimProduct.UnitCost, 2)` enriched via `ProductID` lookup in `src/transform.py` |
| `Profit` | `warehouse.FactSales` | `ROUND(Revenue - Cost, 2)` computed in `src/transform.py` |
