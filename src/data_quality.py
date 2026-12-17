"""Data quality checks and CSV quality report generation."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.config import PROCESSED_DATA_DIR, ensure_directories
from src.transform import TransformationResult


@dataclass(frozen=True)
class DataQualityCheckResult:
    """Single data-quality check record matching the CSV and SQL audit schema."""

    validation_name: str
    table_name: str
    total_records_checked: int
    failed_records: int
    validation_status: str

    def to_dict(self) -> dict[str, object]:
        """Serialize check result for DataFrame / CSV / SQL insertion."""
        return {
            "ValidationName": self.validation_name,
            "TableName": self.table_name,
            "TotalRecordsChecked": self.total_records_checked,
            "FailedRecords": self.failed_records,
            "ValidationStatus": self.validation_status,
        }


def _status_from_failures(failed_count: int, warn_only: bool = False) -> str:
    """Classify a check as PASS, WARN (defects quarantined), or FAIL."""
    if failed_count == 0:
        return "PASS"
    return "WARN" if warn_only else "FAIL"


def run_data_quality_checks(
    result: TransformationResult,
    output_dir: Path = PROCESSED_DATA_DIR,
    logger: logging.Logger | None = None,
) -> pd.DataFrame:
    """Execute the 7 core data-quality and reconciliation checks and save CSV report."""
    ensure_directories()
    log = logger or logging.getLogger("enterprise_sales_dw")
    stats = result.stats
    clean_sales = result.sales

    # 1. Missing-value validation (source defects detected & quarantined)
    check_missing = DataQualityCheckResult(
        validation_name="Missing-value validation",
        table_name="staging.StgSales (raw)",
        total_records_checked=stats.raw_sales_count,
        failed_records=stats.missing_value_sales_failures,
        validation_status=_status_from_failures(stats.missing_value_sales_failures, warn_only=True),
    )

    # 2. Duplicate-record detection (raw duplicates detected & quarantined)
    check_duplicates = DataQualityCheckResult(
        validation_name="Duplicate-record detection",
        table_name="staging.StgSales (raw)",
        total_records_checked=stats.raw_sales_count,
        failed_records=stats.duplicate_sales_count,
        validation_status=_status_from_failures(stats.duplicate_sales_count, warn_only=True),
    )

    # 3. Invalid quantity validation (raw invalid quantities quarantined; post-clean verified = 0)
    post_invalid_qty = int((clean_sales["Quantity"] <= 0).sum())
    check_quantity = DataQualityCheckResult(
        validation_name="Invalid quantity validation",
        table_name="warehouse.FactSales (clean)",
        total_records_checked=len(clean_sales),
        failed_records=post_invalid_qty,
        validation_status=_status_from_failures(post_invalid_qty),
    )

    # 4. Invalid price validation (post-clean verified = 0)
    post_invalid_price = int((clean_sales["UnitPrice"] <= 0).sum())
    check_price = DataQualityCheckResult(
        validation_name="Invalid price validation",
        table_name="warehouse.FactSales (clean)",
        total_records_checked=len(clean_sales),
        failed_records=post_invalid_price,
        validation_status=_status_from_failures(post_invalid_price),
    )

    # 5. Foreign-key validation against cleaned dimensions
    valid_cust = set(result.customers["CustomerID"])
    valid_prod = set(result.products["ProductID"])
    valid_store = set(result.stores["StoreID"])
    valid_dates = set(result.dim_date["FullDate"])

    fk_failures = int(
        (
            ~clean_sales["CustomerID"].isin(valid_cust)
            | ~clean_sales["ProductID"].isin(valid_prod)
            | ~clean_sales["StoreID"].isin(valid_store)
            | ~clean_sales["OrderDate"].isin(valid_dates)
        ).sum()
    )
    check_fk = DataQualityCheckResult(
        validation_name="Foreign-key validation",
        table_name="warehouse.FactSales (clean)",
        total_records_checked=len(clean_sales),
        failed_records=fk_failures,
        validation_status=_status_from_failures(fk_failures),
    )

    # 6. Revenue calculation validation: Revenue == round(Quantity * UnitPrice - Discount, 2)
    expected_revenue = (clean_sales["Quantity"] * clean_sales["UnitPrice"] - clean_sales["Discount"]).round(2)
    rev_mismatch = int(((clean_sales["Revenue"] - expected_revenue).abs() > 0.01).sum() + (clean_sales["Revenue"] <= 0).sum())
    check_revenue = DataQualityCheckResult(
        validation_name="Revenue calculation validation",
        table_name="warehouse.FactSales (clean)",
        total_records_checked=len(clean_sales),
        failed_records=rev_mismatch,
        validation_status=_status_from_failures(rev_mismatch),
    )

    # 7. Source-to-target row-count reconciliation: raw == valid + rejected
    recon_diff = abs(stats.raw_sales_count - (stats.valid_sales_count + stats.rejected_sales_count))
    check_reconciliation = DataQualityCheckResult(
        validation_name="Source-to-target row-count reconciliation",
        table_name="raw -> clean + rejected",
        total_records_checked=stats.raw_sales_count,
        failed_records=recon_diff,
        validation_status=_status_from_failures(recon_diff),
    )

    checks = [
        check_missing,
        check_duplicates,
        check_quantity,
        check_price,
        check_fk,
        check_revenue,
        check_reconciliation,
    ]
    report_df = pd.DataFrame([c.to_dict() for c in checks])
    report_path = output_dir / "data_quality_report.csv"
    report_df.to_csv(report_path, index=False)

    log.info("Saved data-quality report to %s", report_path)
    return report_df
