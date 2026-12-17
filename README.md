# Enterprise Sales Data Warehouse & BI Reporting System

A practical, end-to-end **Data Analyst – Data Modelling & BI** portfolio project built with **Microsoft SQL Server**, **Python (Pandas, SQLAlchemy, pyodbc)**, **Power BI**, and **pytest**.

---

## Business Problem

Retail reporting often breaks down when raw sales extracts contain duplicate transactions, missing customer attributes, inconsistent product categories (e.g., `Elec.`, `office-supplies`), negative quantities, and broken product/customer references. This project builds a centralized, auditable **Star Schema Data Warehouse** that cleans, reconciles, and surfaces trustworthy KPIs for Power BI and Excel.

---

## Architecture Overview

```
Raw CSVs (data/raw)
   └─▶ Python ETL (extract.py -> transform.py -> data_quality.py -> load.py)
          ├─▶ Quarantined Rejects (data/rejected/rejected_sales.csv)
          ├─▶ Quality Report CSV (data/processed/data_quality_report.csv)
          └─▶ SQL Server (EnterpriseSalesDW)
                 ├─ staging.*    (landing tables)
                 ├─ warehouse.*  (DimCustomer, DimProduct, DimStore, DimDate, FactSales)
                 ├─ audit.*      (PipelineExecution, DataQualityCheck)
                 └─ reporting.*  (vw_SalesSummary, vw_MonthlySales, vw_ProductPerformance,
                                  vw_RegionPerformance, vw_CustomerSales, vw_DataQualitySummary)
                        └─▶ Power BI Desktop (3-page report) & Excel
```

---

## Project Structure

```
Enterprise-Sales-Data-Warehouse-BI/
├── data/
│   ├── raw/                  # Immutable source CSVs (synthetic, seed=42)
│   ├── processed/            # Cleaned CSVs & data_quality_report.csv
│   └── rejected/             # Quarantined records with RejectionReason
├── database/
│   ├── 01_create_database.sql
│   ├── 02_create_schemas.sql
│   ├── 03_create_dimensions.sql
│   ├── 04_create_fact_table.sql
│   ├── 05_create_staging_tables.sql
│   ├── 06_create_reporting_views.sql
│   └── 07_validation_queries.sql
├── src/
│   ├── config.py             # Env config, logging, SQL Server engine & connection test
│   ├── generate_data.py      # Synthetic retail dataset generator (15,045 sales rows)
│   ├── extract.py            # CSV extraction & schema validation
│   ├── transform.py          # Cleaning, standardization, enrichment, rejection tracking
│   ├── data_quality.py       # 7 data-quality & reconciliation checks
│   ├── load.py               # Transactional staging -> dim -> fact -> audit SQL load
│   └── pipeline.py           # End-to-end ETL orchestrator
├── powerbi/
│   ├── dashboard_design.md   # 3-page dashboard specification
│   ├── dax_measures.md       # Documented DAX KPIs
│   └── power_query_steps.md  # SQL Server Power Query & M transformation steps
├── docs/
│   ├── architecture.md       # Star Schema, SQL Server setup, & Azure deployment guide
│   ├── data_dictionary.md    # Dataset provenance & table/column definitions
│   ├── data_lineage.md       # Source-to-BI lineage
│   └── transformation_rules.md
├── tests/
│   ├── test_transform.py
│   └── test_data_quality.py
├── logs/
├── .env.example
├── .gitignore
├── requirements.txt
├── run_project.bat
└── README.md
```

---

## Dataset Summary

- **Provenance**: Synthetic retail dataset (`src/generate_data.py`, `seed=42`) created specifically for safe portfolio sharing and controlled quality testing.
- **Scale**:
  - `500` clean customers (`504` raw with 4 duplicates)
  - `50` clean products (`52` raw with messy category labels & 2 duplicates)
  - `5` stores across `4` regions (`North`, `South`, `East`, `West`)
  - `14,825` clean sales line items across `15` months (`2025-01` to `2026-03`) from `15,045` raw rows (`220` defective rows quarantined)

---

## Setup & Execution Guide

### 1. Prerequisites

- Microsoft SQL Server (local instance, e.g., `localhost` or `.\SQLEXPRESS`)
- ODBC Driver 18 for SQL Server (or ODBC Driver 17)
- Python 3.11+
- SQL Server Management Studio (SSMS) & Power BI Desktop (for querying & visualizing)

### 2. Configure Environment Variables

Copy `.env.example` to `.env` (never commit `.env` to Git):

```powershell
copy .env.example .env
```

For local Windows Authentication on the default instance (`MSSQLSERVER`), keep:

```ini
DB_SERVER=localhost
DB_NAME=EnterpriseSalesDW
DB_AUTH_MODE=windows
DB_DRIVER=ODBC Driver 18 for SQL Server
DB_ENCRYPT=yes
DB_TRUST_SERVER_CERTIFICATE=yes
```

*(See `docs/architecture.md` if you need to look up a named instance via SSMS or SQL Server Configuration Manager.)*

### 3. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 4. Create the SQL Server Database & Objects

Run `database/01_create_database.sql` through `database/06_create_reporting_views.sql` in order inside SSMS (or via PowerShell/Python).

### 5. Run the Pipeline & Tests

```powershell
# Test SQL Server connection
python -m src.config

# Run full ETL pipeline (idempotent on reruns)
python -m src.pipeline

# Run unit tests
python -m pytest -v
```

Or run everything at once using `run_project.bat`.

---

## Core Business Metrics

- **Revenue** = `Quantity * UnitPrice - Discount`
- **Profit** = `Revenue - Cost`
- **Order Count** = `COUNT(DISTINCT OrderID)` *(prevents line-item double counting)*
- **Average Order Value (AOV)** = `Revenue / COUNT(DISTINCT OrderID)`
- **Profit Margin** = `Profit / Revenue`

---

## Power BI & Azure Exposure

- **Power BI**: Connect to `reporting.vw_SalesSummary`, `reporting.vw_ProductPerformance`, `reporting.vw_RegionPerformance`, and `reporting.vw_DataQualitySummary` using the steps in `powerbi/power_query_steps.md`, add the DAX measures in `powerbi/dax_measures.md`, and build the 3-page report in `powerbi/dashboard_design.md`.
- **Azure**: See `docs/architecture.md` for migrating `EnterpriseSalesDW` to **Azure SQL Database** and orchestrating loads with **Azure Data Factory**.
