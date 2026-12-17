"""Extract raw CSV datasets and validate required source schemas."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from src.config import RAW_DATA_DIR

REQUIRED_COLUMNS: dict[str, list[str]] = {
    "customers": ["CustomerID", "CustomerName", "Email", "Segment", "City", "State", "Region", "JoinDate"],
    "products": ["ProductID", "ProductName", "Category", "SubCategory", "Brand", "UnitCost", "ListPrice"],
    "stores": ["StoreID", "StoreName", "StoreType", "City", "State", "Region", "OpenDate"],
    "sales": ["OrderID", "LineNumber", "OrderDate", "CustomerID", "ProductID", "StoreID", "Quantity", "UnitPrice", "Discount"],
}


@dataclass
class ExtractedDatasets:
    """Container for extracted raw DataFrames and source row counts."""

    customers: pd.DataFrame
    products: pd.DataFrame
    stores: pd.DataFrame
    sales: pd.DataFrame
    source_counts: dict[str, int]


def _read_and_validate_csv(file_path: Path, dataset_name: str, logger: logging.Logger) -> pd.DataFrame:
    """Read a CSV file and verify that all required columns are present."""
    if not file_path.exists():
        raise FileNotFoundError(f"Required raw source file not found: {file_path}")

    try:
        df = pd.read_csv(file_path, dtype=str, keep_default_na=True)
    except Exception as exc:
        raise RuntimeError(f"Failed to read CSV file {file_path}: {exc}") from exc

    if df.empty:
        raise ValueError(f"Source CSV file is empty: {file_path}")

    df.columns = [str(col).strip() for col in df.columns]
    expected_cols = REQUIRED_COLUMNS[dataset_name]
    missing_cols = [col for col in expected_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Source file '{file_path.name}' is missing required columns: {missing_cols}")

    logger.info("Extracted %-10s | File: %-15s | Rows: %d", dataset_name, file_path.name, len(df))
    return df


def extract_all(raw_dir: Path = RAW_DATA_DIR, logger: logging.Logger | None = None) -> ExtractedDatasets:
    """Extract all raw CSV source files and return validated DataFrames."""
    log = logger or logging.getLogger("enterprise_sales_dw")
    customers = _read_and_validate_csv(raw_dir / "customers.csv", "customers", log)
    products = _read_and_validate_csv(raw_dir / "products.csv", "products", log)
    stores = _read_and_validate_csv(raw_dir / "stores.csv", "stores", log)
    sales = _read_and_validate_csv(raw_dir / "sales.csv", "sales", log)

    counts = {
        "customers": len(customers),
        "products": len(products),
        "stores": len(stores),
        "sales": len(sales),
    }
    return ExtractedDatasets(
        customers=customers,
        products=products,
        stores=stores,
        sales=sales,
        source_counts=counts,
    )
