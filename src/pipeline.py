"""End-to-end ETL pipeline orchestrator."""

from __future__ import annotations

from src.config import get_engine, setup_logging, test_connection
from src.data_quality import run_data_quality_checks
from src.extract import extract_all
from src.generate_data import generate_all
from src.load import load_warehouse, record_failed_execution
from src.transform import transform_all


def run_pipeline() -> None:
    """Execute Extract -> Transform -> Data Quality -> Load -> Reconciliation."""
    logger = setup_logging()
    logger.info("=== Starting Enterprise Sales DW ETL Pipeline ===")

    # Ensure raw source CSVs exist (never overwrites existing raw files)
    generate_all(force=False)

    # Verify SQL Server connection early with clear guidance if unavailable
    ok, message = test_connection()
    if not ok:
        logger.error(message)
        raise SystemExit(1)
    logger.info(message)

    engine = get_engine()

    try:
        extracted = extract_all(logger=logger)
        transformed = transform_all(extracted, logger=logger)
        dq_report = run_data_quality_checks(transformed, logger=logger)
        summary = load_warehouse(engine, transformed, dq_report, logger=logger)

        logger.info(
            "Reconciliation | Source Sales: %d | Valid Staged: %d | Rejected: %d | "
            "New Fact Rows Inserted: %d | Warehouse FactSales Total: %d",
            transformed.stats.raw_sales_count,
            summary.staged_sales_count,
            transformed.stats.rejected_sales_count,
            summary.fact_inserted_count,
            summary.fact_total_count,
        )
        logger.info("=== Pipeline Finished Successfully (ExecutionID=%d) ===", summary.execution_id)
    except Exception as exc:
        logger.exception("Pipeline failed: %s", exc)
        record_failed_execution(engine, str(exc))
        raise SystemExit(1) from exc


if __name__ == "__main__":
    run_pipeline()
