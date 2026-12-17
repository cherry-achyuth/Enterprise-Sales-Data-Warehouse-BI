# System Architecture & Azure Deployment Guide

## 1. End-to-End Architecture

This project implements a practical, single-node **Star Schema Data Warehouse** on Microsoft SQL Server fed by a modular Python ETL pipeline and consumed by Power BI and Excel.

```mermaid
flowchart LR
    RAW["Raw CSV Files<br/>data/raw/"] --> EXT["Extract<br/>src/extract.py"]
    EXT --> TRN["Transform & Clean<br/>src/transform.py"]
    TRN --> PROC["Clean CSVs<br/>data/processed/"]
    TRN --> REJ["Rejected CSVs<br/>data/rejected/"]
    TRN --> DQ["Data Quality Checks<br/>src/data_quality.py"]
    DQ --> DQRPT["DQ Report CSV<br/>data_quality_report.csv"]
    PROC --> LOAD["SQL Load<br/>src/load.py"]
    DQRPT --> LOAD
    LOAD --> STG["SQL Server<br/>staging.*"]
    STG --> WH["SQL Server<br/>warehouse.* (Star Schema)"]
    LOAD --> AUD["SQL Server<br/>audit.*"]
    WH --> REP["SQL Views<br/>reporting.vw_*"]
    AUD --> REP
    REP --> PBI["Power BI Desktop & Excel"]
```

---

## 2. Star Schema Design & Table Purposes

The `warehouse` schema follows a **Kimball-style Star Schema** with one central fact table surrounded by four descriptive dimension tables. Type-1 overwrites are used on dimensions to keep the model clean and easy to maintain.

| Table | Role | Grain / Purpose |
| :--- | :--- | :--- |
| `warehouse.FactSales` | **Fact Table** | **One row per sales transaction line item** (`OrderID` + `LineNumber`). Stores additive measures (`Quantity`, `Revenue`, `Cost`, `Profit`), `UnitPrice`, `Discount`, and foreign keys to all dimensions. |
| `warehouse.DimCustomer` | **Dimension** | Answers **who** purchased (`CustomerName`, `Segment`, `City`, `State`, `Region`). Uses `CustomerKey` (`IDENTITY`) as surrogate key and `CustomerID` as unique business key. |
| `warehouse.DimProduct` | **Dimension** | Answers **what** was sold (`ProductName`, standardized `Category`, `SubCategory`, `Brand`, `UnitCost`, `ListPrice`). |
| `warehouse.DimStore` | **Dimension** | Answers **where** the sale occurred (`StoreName`, `StoreType`, `City`, `State`, `Region`). |
| `warehouse.DimDate` | **Dimension** | Answers **when** the sale occurred (`FullDate`, `MonthNumber`, `MonthName`, `MonthYear`, `QuarterName`, `CalendarYear`, `IsWeekend`). Uses `YYYYMMDD` integer `DateKey`. |

---

## 3. SQL Server Local Configuration Guide

### Identifying Your SQL Server Instance Name

If you are unsure of your local SQL Server instance name:

1. **Via SQL Server Configuration Manager**:
   - Press `Win + R`, type `SQLServerManager16.msc` (or search *SQL Server Configuration Manager* in the Start menu).
   - Click **SQL Server Services** and check the service name in parentheses:
     - `SQL Server (MSSQLSERVER)` -> Default instance; connect using `localhost` or `.`
     - `SQL Server (SQLEXPRESS)` -> Named instance; connect using `localhost\SQLEXPRESS` or `.\SQLEXPRESS`
2. **Via SQL Server Management Studio (SSMS)**:
   - Open SSMS and expand **Browse for more -> Local Servers** in the Connect dialog, or run `SELECT @@SERVERNAME;` once connected.

### Authentication Modes

Configure `.env` (copied from `.env.example`, never committed to Git):

- **Windows Authentication** (recommended for local dev):
  ```ini
  DB_SERVER=localhost
  DB_NAME=EnterpriseSalesDW
  DB_AUTH_MODE=windows
  DB_DRIVER=ODBC Driver 18 for SQL Server
  DB_ENCRYPT=yes
  DB_TRUST_SERVER_CERTIFICATE=yes
  ```
- **SQL Server Authentication**:
  Set `DB_AUTH_MODE=sql` and fill `DB_USER` and `DB_PASSWORD` in `.env`.

---

## 4. Basic Azure Deployment Architecture (Cloud Migration Path)

To move this local warehouse into Microsoft Azure without redesigning the data model:

```mermaid
flowchart LR
    BLOB["Azure Blob Storage<br/>(Raw CSV Landing)"] --> ADF["Azure Data Factory<br/>(Copy & Pipeline Orchestration)"]
    ADF --> AZSQL["Azure SQL Database<br/>(EnterpriseSalesDW)"]
    AZSQL --> PBIS["Power BI Service<br/>(Scheduled Dataset Refresh)"]
```

### How Each Component Maps to Azure

1. **Database -> Azure SQL Database**:
   - Provision a Basic or General Purpose Serverless **Azure SQL Database** named `EnterpriseSalesDW`.
   - Run scripts `database/02_create_schemas.sql` through `database/06_create_reporting_views.sql` directly against the Azure SQL database (no `CREATE DATABASE` needed since Azure provisions the DB).
   - Update `.env` (`DB_SERVER=yourserver.database.windows.net`, `DB_AUTH_MODE=sql`, `DB_TRUST_SERVER_CERTIFICATE=no`) — the Python `SQLAlchemy` + `pyodbc` loader works identically.
2. **CSV Storage -> Azure Blob Storage / ADLS Gen2**:
   - Store `customers.csv`, `products.csv`, `stores.csv`, and `sales.csv` in a `raw/` blob container and move invalid rows to a `rejected/` container.
3. **Orchestration -> Azure Data Factory (ADF)**:
   - **Option A (Low-Code ADF)**: Use an ADF **Copy Data** activity to load CSVs into `staging.Stg*`, followed by a **Stored Procedure** activity to `MERGE` into `warehouse.Dim*` and `warehouse.FactSales` and log into `audit.PipelineExecution`.
   - **Option B (Hybrid Python)**: Keep the Python ETL script running on a lightweight VM or Azure Container Instance on a schedule, writing directly to Azure SQL Database.
4. **BI -> Power BI Service**:
   - Publish the `.pbix` report to a Power BI Workspace and configure scheduled refresh using Azure SQL credentials (no on-premises data gateway required).
