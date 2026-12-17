"""Data cleaning, standardization, enrichment, and rejection tracking."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src.config import PROCESSED_DATA_DIR, REJECTED_DATA_DIR, ensure_directories
from src.extract import ExtractedDatasets

CATEGORY_MAPPING: dict[str, str] = {
    "electronics": "Electronics",
    "elec": "Electronics",
    "elec.": "Electronics",
    "furniture": "Furniture",
    "furn": "Furniture",
    "furn.": "Furniture",
    "office supplies": "Office Supplies",
    "office-supplies": "Office Supplies",
    "office  supplies": "Office Supplies",
    "apparel": "Apparel",
    "apparel & wear": "Apparel",
}


@dataclass
class TransformationStats:
    """Detailed counts captured during transformation for DQ and audit reporting."""

    raw_sales_count: int = 0
    missing_value_sales_failures: int = 0
    duplicate_sales_count: int = 0
    invalid_quantity_count: int = 0
    invalid_price_count: int = 0
    invalid_date_count: int = 0
    invalid_fk_count: int = 0
    invalid_revenue_count: int = 0
    valid_sales_count: int = 0
    rejected_sales_count: int = 0
    duplicate_customer_count: int = 0
    duplicate_product_count: int = 0
    category_standardized_count: int = 0


@dataclass
class TransformationResult:
    """Cleaned warehouse datasets, rejected records, and transformation metrics."""

    customers: pd.DataFrame
    products: pd.DataFrame
    stores: pd.DataFrame
    dim_date: pd.DataFrame
    sales: pd.DataFrame
    rejected_customers: pd.DataFrame
    rejected_products: pd.DataFrame
    rejected_sales: pd.DataFrame
    stats: TransformationStats = field(default_factory=TransformationStats)


def standardize_category(value: object) -> str:
    """Map inconsistent product category strings to canonical category names."""
    if value is None or pd.isna(value):
        return "Uncategorized"
    cleaned = " ".join(str(value).strip().split())
    if not cleaned:
        return "Uncategorized"
    key = cleaned.lower()
    if key in CATEGORY_MAPPING:
        return CATEGORY_MAPPING[key]
    return cleaned.title()


def _clean_text_series(series: pd.Series) -> pd.Series:
    """Trim whitespace and convert blank strings to <NA>."""
    trimmed = series.astype("string").str.strip()
    return trimmed.replace("", pd.NA)


def transform_customers(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Clean customer records, impute optional attributes, and quarantine invalid rows."""
    df = raw_df.copy()
    df.columns = [col.strip() for col in df.columns]
    for col in ["CustomerID", "CustomerName", "Email", "Segment", "City", "State", "Region", "JoinDate"]:
        df[col] = _clean_text_series(df[col])

    rejected_parts: list[pd.DataFrame] = []

    # Reject rows missing primary business key or customer name
    missing_req = df["CustomerID"].isna() | df["CustomerName"].isna()
    if missing_req.any():
        rej = df.loc[missing_req].copy()
        rej["RejectionReason"] = "Missing CustomerID or CustomerName"
        rejected_parts.append(rej)
        df = df.loc[~missing_req].copy()

    # Remove duplicates on CustomerID
    dup_mask = df.duplicated(subset=["CustomerID"], keep="first")
    dup_count = int(dup_mask.sum())
    if dup_count > 0:
        rej = df.loc[dup_mask].copy()
        rej["RejectionReason"] = "Duplicate CustomerID"
        rejected_parts.append(rej)
        df = df.loc[~dup_mask].copy()

    # Impute non-critical missing values per documented rules
    df["Email"] = df["Email"].fillna("unknown@retailmail.com")
    df["Segment"] = df["Segment"].fillna("Consumer")
    df["City"] = df["City"].fillna("Unknown")
    df["State"] = df["State"].fillna("Unknown")
    df["Region"] = df["Region"].fillna("Unassigned")
    df["JoinDate"] = pd.to_datetime(df["JoinDate"], errors="coerce").dt.date

    rejected_df = pd.concat(rejected_parts, ignore_index=True) if rejected_parts else pd.DataFrame()
    return df.reset_index(drop=True), rejected_df, dup_count


def transform_products(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, int, int]:
    """Clean product records, standardize categories, and validate prices."""
    df = raw_df.copy()
    df.columns = [col.strip() for col in df.columns]
    for col in ["ProductID", "ProductName", "Category", "SubCategory", "Brand"]:
        df[col] = _clean_text_series(df[col])

    rejected_parts: list[pd.DataFrame] = []

    missing_req = df["ProductID"].isna() | df["ProductName"].isna()
    if missing_req.any():
        rej = df.loc[missing_req].copy()
        rej["RejectionReason"] = "Missing ProductID or ProductName"
        rejected_parts.append(rej)
        df = df.loc[~missing_req].copy()

    dup_mask = df.duplicated(subset=["ProductID"], keep="first")
    dup_count = int(dup_mask.sum())
    if dup_count > 0:
        rej = df.loc[dup_mask].copy()
        rej["RejectionReason"] = "Duplicate ProductID"
        rejected_parts.append(rej)
        df = df.loc[~dup_mask].copy()

    original_categories = df["Category"].fillna("")
    df["Category"] = df["Category"].apply(standardize_category)
    standardized_count = int((original_categories != df["Category"]).sum())

    df["SubCategory"] = df["SubCategory"].fillna("General")
    df["Brand"] = df["Brand"].fillna("Generic")
    df["UnitCost"] = pd.to_numeric(df["UnitCost"], errors="coerce").round(2)
    df["ListPrice"] = pd.to_numeric(df["ListPrice"], errors="coerce").round(2)

    invalid_price = df["UnitCost"].isna() | df["ListPrice"].isna() | (df["UnitCost"] < 0) | (df["ListPrice"] <= 0)
    if invalid_price.any():
        rej = df.loc[invalid_price].copy()
        rej["RejectionReason"] = "Invalid UnitCost or ListPrice"
        rejected_parts.append(rej)
        df = df.loc[~invalid_price].copy()

    rejected_df = pd.concat(rejected_parts, ignore_index=True) if rejected_parts else pd.DataFrame()
    return df.reset_index(drop=True), rejected_df, dup_count, standardized_count


def transform_stores(raw_df: pd.DataFrame) -> pd.DataFrame:
    """Clean and deduplicate store master records."""
    df = raw_df.copy()
    df.columns = [col.strip() for col in df.columns]
    for col in ["StoreID", "StoreName", "StoreType", "City", "State", "Region"]:
        df[col] = _clean_text_series(df[col])
    df = df.dropna(subset=["StoreID", "StoreName"]).drop_duplicates(subset=["StoreID"], keep="first").copy()
    df["StoreType"] = df["StoreType"].fillna("Standard")
    df["OpenDate"] = pd.to_datetime(df["OpenDate"], errors="coerce").dt.date
    return df.reset_index(drop=True)


def build_dim_date(order_dates: pd.Series) -> pd.DataFrame:
    """Build a complete calendar DimDate table covering all years in the sales dataset."""
    valid_dates = pd.to_datetime(order_dates, errors="coerce").dropna()
    if valid_dates.empty:
        raise ValueError("Cannot build DimDate because no valid OrderDate values exist.")

    min_year = int(valid_dates.dt.year.min())
    max_year = int(valid_dates.dt.year.max())
    full_range = pd.date_range(start=f"{min_year}-01-01", end=f"{max_year}-12-31", freq="D")

    dim_date = pd.DataFrame({"FullDate": full_range})
    dim_date["DateKey"] = dim_date["FullDate"].dt.strftime("%Y%m%d").astype(int)
    dim_date["DayOfMonth"] = dim_date["FullDate"].dt.day.astype(int)
    dim_date["DayName"] = dim_date["FullDate"].dt.day_name()
    dim_date["MonthNumber"] = dim_date["FullDate"].dt.month.astype(int)
    dim_date["MonthName"] = dim_date["FullDate"].dt.month_name()
    dim_date["MonthYear"] = dim_date["FullDate"].dt.strftime("%Y-%m")
    dim_date["QuarterNumber"] = dim_date["FullDate"].dt.quarter.astype(int)
    dim_date["QuarterName"] = "Q" + dim_date["QuarterNumber"].astype(str)
    dim_date["CalendarYear"] = dim_date["FullDate"].dt.year.astype(int)
    dim_date["IsWeekend"] = dim_date["FullDate"].dt.dayofweek.isin([5, 6]).astype(int)
    dim_date["FullDate"] = dim_date["FullDate"].dt.date

    return dim_date[
        [
            "DateKey",
            "FullDate",
            "DayOfMonth",
            "DayName",
            "MonthNumber",
            "MonthName",
            "MonthYear",
            "QuarterNumber",
            "QuarterName",
            "CalendarYear",
            "IsWeekend",
        ]
    ]


def transform_sales(
    raw_sales: pd.DataFrame,
    valid_customers: pd.DataFrame,
    valid_products: pd.DataFrame,
    valid_stores: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, TransformationStats]:
    """Validate, clean, deduplicate, and enrich sales transactions; quarantine rejects."""
    stats = TransformationStats(raw_sales_count=len(raw_sales))
    df = raw_sales.copy()
    df.columns = [col.strip() for col in df.columns]

    for col in ["OrderID", "OrderDate", "CustomerID", "ProductID", "StoreID"]:
        df[col] = _clean_text_series(df[col])

    # Default LineNumber to 1 if blank, and Discount to 0.00 if missing
    df["LineNumber"] = pd.to_numeric(_clean_text_series(df["LineNumber"]), errors="coerce")
    df["Quantity_num"] = pd.to_numeric(_clean_text_series(df["Quantity"]), errors="coerce")
    df["UnitPrice_num"] = pd.to_numeric(_clean_text_series(df["UnitPrice"]), errors="coerce")
    df["Discount_num"] = pd.to_numeric(_clean_text_series(df["Discount"]), errors="coerce").fillna(0.0)
    df["ParsedOrderDate"] = pd.to_datetime(df["OrderDate"], errors="coerce").dt.date

    valid_customer_ids = set(valid_customers["CustomerID"].dropna())
    valid_product_ids = set(valid_products["ProductID"].dropna())
    valid_store_ids = set(valid_stores["StoreID"].dropna())

    # Evaluate independent quality indicators for accurate reporting
    missing_mask = (
        df["OrderID"].isna()
        | df["LineNumber"].isna()
        | df["OrderDate"].isna()
        | df["CustomerID"].isna()
        | df["ProductID"].isna()
        | df["StoreID"].isna()
        | df["Quantity_num"].isna()
        | df["UnitPrice_num"].isna()
    )
    invalid_date_mask = df["OrderDate"].notna() & df["ParsedOrderDate"].isna()
    invalid_qty_mask = df["Quantity_num"].notna() & (df["Quantity_num"] <= 0)
    invalid_price_mask = df["UnitPrice_num"].notna() & (df["UnitPrice_num"] <= 0)
    invalid_discount_mask = df["Discount_num"] < 0
    invalid_fk_mask = (
        (df["CustomerID"].notna() & ~df["CustomerID"].isin(valid_customer_ids))
        | (df["ProductID"].notna() & ~df["ProductID"].isin(valid_product_ids))
        | (df["StoreID"].notna() & ~df["StoreID"].isin(valid_store_ids))
    )

    stats.missing_value_sales_failures = int(missing_mask.sum())
    stats.invalid_date_count = int(invalid_date_mask.sum())
    stats.invalid_quantity_count = int(invalid_qty_mask.sum())
    stats.invalid_price_count = int(invalid_price_mask.sum())
    stats.invalid_fk_count = int(invalid_fk_mask.sum())

    # Build per-row rejection reasons before removing duplicates
    reasons: list[str] = []
    for idx in df.index:
        row_reasons: list[str] = []
        if missing_mask.loc[idx]:
            row_reasons.append("Missing required value")
        if invalid_date_mask.loc[idx]:
            row_reasons.append("Invalid OrderDate")
        if invalid_qty_mask.loc[idx]:
            row_reasons.append("Invalid Quantity (<= 0)")
        if invalid_price_mask.loc[idx]:
            row_reasons.append("Invalid UnitPrice (<= 0)")
        if invalid_discount_mask.loc[idx]:
            row_reasons.append("Negative Discount")
        if invalid_fk_mask.loc[idx]:
            row_reasons.append("Invalid foreign-key reference")
        reasons.append("; ".join(row_reasons))

    df["RejectionReason"] = reasons

    # Deduplicate on exact rows first, then on natural line grain (OrderID, LineNumber)
    exact_dup_mask = df.duplicated(
        subset=["OrderID", "LineNumber", "OrderDate", "CustomerID", "ProductID", "StoreID", "Quantity", "UnitPrice", "Discount"],
        keep="first",
    )
    key_dup_mask = (~exact_dup_mask) & df["OrderID"].notna() & df["LineNumber"].notna() & df.duplicated(
        subset=["OrderID", "LineNumber"],
        keep="first",
    )
    all_dup_mask = exact_dup_mask | key_dup_mask
    stats.duplicate_sales_count = int(all_dup_mask.sum())

    df.loc[all_dup_mask & (df["RejectionReason"] == ""), "RejectionReason"] = "Duplicate record"
    df.loc[all_dup_mask & (df["RejectionReason"] != "Duplicate record") & (df["RejectionReason"] != ""), "RejectionReason"] = (
        df.loc[all_dup_mask & (df["RejectionReason"] != "Duplicate record") & (df["RejectionReason"] != ""), "RejectionReason"]
        + "; Duplicate record"
    )

    rejected_parts: list[pd.DataFrame] = []
    invalid_initial_mask = (df["RejectionReason"] != "")
    if invalid_initial_mask.any():
        rejected_parts.append(df.loc[invalid_initial_mask].copy())

    clean = df.loc[~invalid_initial_mask].copy()

    # Enforce integer & decimal types
    clean["LineNumber"] = clean["LineNumber"].astype(int)
    clean["Quantity"] = clean["Quantity_num"].astype(int)
    clean["UnitPrice"] = clean["UnitPrice_num"].round(2)
    clean["Discount"] = clean["Discount_num"].round(2)
    clean["OrderDate"] = clean["ParsedOrderDate"]

    # Enrich with UnitCost from DimProduct and calculate Revenue, Cost, Profit
    product_costs = valid_products[["ProductID", "UnitCost"]].copy()
    clean = clean.merge(product_costs, on="ProductID", how="left")

    clean["Revenue"] = (clean["Quantity"] * clean["UnitPrice"] - clean["Discount"]).round(2)
    clean["Cost"] = (clean["Quantity"] * clean["UnitCost"]).round(2)
    clean["Profit"] = (clean["Revenue"] - clean["Cost"]).round(2)

    # Reject rows where excessive discount produced non-positive Revenue
    invalid_rev_mask = clean["Revenue"] <= 0
    stats.invalid_revenue_count = int(invalid_rev_mask.sum())
    if invalid_rev_mask.any():
        rev_rej = clean.loc[invalid_rev_mask].copy()
        rev_rej["RejectionReason"] = "Invalid Revenue (<= 0 after discount)"
        rejected_parts.append(rev_rej)
        clean = clean.loc[~invalid_rev_mask].copy()

    final_cols = [
        "OrderID",
        "LineNumber",
        "OrderDate",
        "CustomerID",
        "ProductID",
        "StoreID",
        "Quantity",
        "UnitPrice",
        "Discount",
        "Revenue",
        "Cost",
        "Profit",
    ]
    clean = clean[final_cols].reset_index(drop=True)

    if rejected_parts:
        raw_cols = list(raw_sales.columns) + ["RejectionReason"]
        rejected_df = pd.concat(rejected_parts, ignore_index=True)
        rejected_df = rejected_df[[c for c in raw_cols if c in rejected_df.columns]].reset_index(drop=True)
    else:
        rejected_df = pd.DataFrame(columns=list(raw_sales.columns) + ["RejectionReason"])

    stats.valid_sales_count = len(clean)
    stats.rejected_sales_count = len(rejected_df)
    return clean, rejected_df, stats


def transform_all(
    extracted: ExtractedDatasets,
    processed_dir: Path = PROCESSED_DATA_DIR,
    rejected_dir: Path = REJECTED_DATA_DIR,
    logger: logging.Logger | None = None,
) -> TransformationResult:
    """Run all transformations and persist processed & rejected CSV outputs."""
    ensure_directories()
    log = logger or logging.getLogger("enterprise_sales_dw")

    customers, rejected_customers, dup_cust = transform_customers(extracted.customers)
    products, rejected_products, dup_prod, cat_std = transform_products(extracted.products)
    stores = transform_stores(extracted.stores)
    sales, rejected_sales, stats = transform_sales(extracted.sales, customers, products, stores)
    dim_date = build_dim_date(sales["OrderDate"])

    stats.duplicate_customer_count = dup_cust
    stats.duplicate_product_count = dup_prod
    stats.category_standardized_count = cat_std

    # Write processed and rejected CSV files for traceability
    customers.to_csv(processed_dir / "clean_customers.csv", index=False)
    products.to_csv(processed_dir / "clean_products.csv", index=False)
    stores.to_csv(processed_dir / "clean_stores.csv", index=False)
    dim_date.to_csv(processed_dir / "clean_dim_date.csv", index=False)
    sales.to_csv(processed_dir / "clean_sales.csv", index=False)

    rejected_sales.to_csv(rejected_dir / "rejected_sales.csv", index=False)
    if not rejected_customers.empty:
        rejected_customers.to_csv(rejected_dir / "rejected_customers.csv", index=False)
    if not rejected_products.empty:
        rejected_products.to_csv(rejected_dir / "rejected_products.csv", index=False)

    log.info(
        "Transformed datasets | Customers: %d | Products: %d (categories standardized: %d) | "
        "Stores: %d | Valid Sales: %d | Rejected Sales: %d",
        len(customers),
        len(products),
        cat_std,
        len(stores),
        len(sales),
        len(rejected_sales),
    )

    return TransformationResult(
        customers=customers,
        products=products,
        stores=stores,
        dim_date=dim_date,
        sales=sales,
        rejected_customers=rejected_customers,
        rejected_products=rejected_products,
        rejected_sales=rejected_sales,
        stats=stats,
    )
