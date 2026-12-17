"""Load staged, dimension, fact, and audit tables into SQL Server."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.transform import TransformationResult


@dataclass(frozen=True)
class LoadSummary:
    """Summary of records loaded into SQL Server."""

    execution_id: int
    staged_sales_count: int
    fact_inserted_count: int
    fact_total_count: int


def _insert_dataframe(conn, df: pd.DataFrame, schema: str, table: str, chunksize: int = 1000) -> int:
    """Insert DataFrame rows into a SQL Server table using parameterized INSERT statements."""
    if df.empty:
        return 0

    cols = list(df.columns)
    col_list = ", ".join(f"[{c}]" for c in cols)
    param_list = ", ".join(f":{c}" for c in cols)
    stmt = text(f"INSERT INTO [{schema}].[{table}] ({col_list}) VALUES ({param_list})")

    records = df.where(pd.notnull(df), None).to_dict(orient="records")
    for start in range(0, len(records), chunksize):
        conn.execute(stmt, records[start : start + chunksize])
    return len(records)


def _merge_dimensions(conn) -> None:
    """Upsert dimension tables from staging tables without creating duplicates."""
    conn.execute(
        text(
            """
            MERGE warehouse.DimCustomer AS tgt
            USING staging.StgCustomers AS src
               ON tgt.CustomerID = src.CustomerID
            WHEN MATCHED THEN
                UPDATE SET
                    tgt.CustomerName = src.CustomerName,
                    tgt.Email        = src.Email,
                    tgt.Segment      = src.Segment,
                    tgt.City         = src.City,
                    tgt.State        = src.State,
                    tgt.Region       = src.Region,
                    tgt.JoinDate     = src.JoinDate
            WHEN NOT MATCHED BY TARGET THEN
                INSERT (CustomerID, CustomerName, Email, Segment, City, State, Region, JoinDate)
                VALUES (src.CustomerID, src.CustomerName, src.Email, src.Segment, src.City, src.State, src.Region, src.JoinDate);
            """
        )
    )

    conn.execute(
        text(
            """
            MERGE warehouse.DimProduct AS tgt
            USING staging.StgProducts AS src
               ON tgt.ProductID = src.ProductID
            WHEN MATCHED THEN
                UPDATE SET
                    tgt.ProductName = src.ProductName,
                    tgt.Category    = src.Category,
                    tgt.SubCategory = src.SubCategory,
                    tgt.Brand       = src.Brand,
                    tgt.UnitCost    = src.UnitCost,
                    tgt.ListPrice   = src.ListPrice
            WHEN NOT MATCHED BY TARGET THEN
                INSERT (ProductID, ProductName, Category, SubCategory, Brand, UnitCost, ListPrice)
                VALUES (src.ProductID, src.ProductName, src.Category, src.SubCategory, src.Brand, src.UnitCost, src.ListPrice);
            """
        )
    )

    conn.execute(
        text(
            """
            MERGE warehouse.DimStore AS tgt
            USING staging.StgStores AS src
               ON tgt.StoreID = src.StoreID
            WHEN MATCHED THEN
                UPDATE SET
                    tgt.StoreName = src.StoreName,
                    tgt.StoreType = src.StoreType,
                    tgt.City      = src.City,
                    tgt.State     = src.State,
                    tgt.Region    = src.Region,
                    tgt.OpenDate  = src.OpenDate
            WHEN NOT MATCHED BY TARGET THEN
                INSERT (StoreID, StoreName, StoreType, City, State, Region, OpenDate)
                VALUES (src.StoreID, src.StoreName, src.StoreType, src.City, src.State, src.Region, src.OpenDate);
            """
        )
    )


def _merge_dim_date(conn, dim_date_df: pd.DataFrame) -> None:
    """Insert any missing calendar dates into warehouse.DimDate."""
    existing_keys = {
        row[0] for row in conn.execute(text("SELECT DateKey FROM warehouse.DimDate")).fetchall()
    }
    new_dates = dim_date_df.loc[~dim_date_df["DateKey"].isin(existing_keys)].copy()
    if not new_dates.empty:
        _insert_dataframe(conn, new_dates, schema="warehouse", table="DimDate")


def _load_fact_sales(conn) -> int:
    """Insert new FactSales line items from StgSales while skipping existing (OrderID, LineNumber)."""
    insert_sql = text(
        """
        INSERT INTO warehouse.FactSales (
            OrderID, LineNumber, CustomerKey, ProductKey, StoreKey, DateKey,
            Quantity, UnitPrice, Discount, Revenue, Cost, Profit
        )
        SELECT
            s.OrderID,
            s.LineNumber,
            dc.CustomerKey,
            dp.ProductKey,
            ds.StoreKey,
            dd.DateKey,
            s.Quantity,
            s.UnitPrice,
            s.Discount,
            s.Revenue,
            s.Cost,
            s.Profit
        FROM staging.StgSales s
        INNER JOIN warehouse.DimCustomer dc ON s.CustomerID = dc.CustomerID
        INNER JOIN warehouse.DimProduct  dp ON s.ProductID  = dp.ProductID
        INNER JOIN warehouse.DimStore    ds ON s.StoreID    = ds.StoreID
        INNER JOIN warehouse.DimDate     dd ON s.OrderDate  = dd.FullDate
        WHERE NOT EXISTS (
            SELECT 1
            FROM warehouse.FactSales f
            WHERE f.OrderID = s.OrderID
              AND f.LineNumber = s.LineNumber
        );
        """
    )
    res = conn.execute(insert_sql)
    return int(res.rowcount or 0)


def load_warehouse(
    engine: Engine,
    transformed: TransformationResult,
    dq_report: pd.DataFrame,
    pipeline_name: str = "EnterpriseSalesDW_ETL",
    logger: logging.Logger | None = None,
) -> LoadSummary:
    """Execute staging -> validation -> dimension -> fact -> audit load inside a transaction."""
    log = logger or logging.getLogger("enterprise_sales_dw")

    with engine.begin() as conn:
        # 1. Load staging tables (truncate & reload)
        for tbl in ("StgCustomers", "StgProducts", "StgStores", "StgSales"):
            conn.execute(text(f"TRUNCATE TABLE staging.{tbl};"))

        _insert_dataframe(conn, transformed.customers, "staging", "StgCustomers")
        _insert_dataframe(conn, transformed.products, "staging", "StgProducts")
        _insert_dataframe(conn, transformed.stores, "staging", "StgStores")
        staged_sales_count = _insert_dataframe(conn, transformed.sales, "staging", "StgSales")

        # 2. Validate staging records
        stg_count = int(conn.execute(text("SELECT COUNT(*) FROM staging.StgSales")).scalar_one())
        if stg_count != len(transformed.sales):
            raise RuntimeError(
                f"Staging validation mismatch: expected {len(transformed.sales)} rows, found {stg_count}."
            )

        # 3. Load dimension tables (idempotent upsert)
        _merge_dimensions(conn)
        _merge_dim_date(conn, transformed.dim_date)

        # 4. Load fact table (idempotent insert)
        fact_inserted = _load_fact_sales(conn)
        fact_total = int(conn.execute(text("SELECT COUNT(*) FROM warehouse.FactSales")).scalar_one())

        # 5. Record execution metadata and data-quality checks in audit schema
        exec_row = conn.execute(
            text(
                """
                INSERT INTO audit.PipelineExecution (
                    PipelineName, SourceRecordCount, LoadedRecordCount,
                    RejectedRecordCount, DuplicateRecordCount, Status, ErrorMessage
                )
                OUTPUT INSERTED.ExecutionID
                VALUES (
                    :pipeline_name, :source_count, :loaded_count,
                    :rejected_count, :duplicate_count, :status, NULL
                );
                """
            ),
            {
                "pipeline_name": pipeline_name,
                "source_count": transformed.stats.raw_sales_count,
                "loaded_count": stg_count,
                "rejected_count": transformed.stats.rejected_sales_count,
                "duplicate_count": transformed.stats.duplicate_sales_count,
                "status": "SUCCESS",
            },
        ).one()
        execution_id = int(exec_row[0])

        dq_rows = dq_report.copy()
        dq_rows.insert(0, "ExecutionID", execution_id)
        _insert_dataframe(conn, dq_rows, "audit", "DataQualityCheck")

    log.info(
        "SQL Server load complete | ExecutionID: %d | Staged Sales: %d | Fact Inserted: %d | "
        "Total Fact Rows: %d | Rejected: %d",
        execution_id,
        staged_sales_count,
        fact_inserted,
        fact_total,
        transformed.stats.rejected_sales_count,
    )
    return LoadSummary(
        execution_id=execution_id,
        staged_sales_count=staged_sales_count,
        fact_inserted_count=fact_inserted,
        fact_total_count=fact_total,
    )


def record_failed_execution(
    engine: Engine,
    error_message: str,
    pipeline_name: str = "EnterpriseSalesDW_ETL",
) -> None:
    """Best-effort logging of a failed pipeline run into audit.PipelineExecution."""
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO audit.PipelineExecution (
                        PipelineName, SourceRecordCount, LoadedRecordCount,
                        RejectedRecordCount, DuplicateRecordCount, Status, ErrorMessage
                    )
                    VALUES (:pipeline_name, 0, 0, 0, 0, 'FAILED', :error_message);
                    """
                ),
                {"pipeline_name": pipeline_name, "error_message": error_message[:1000]},
            )
    except Exception:
        pass
