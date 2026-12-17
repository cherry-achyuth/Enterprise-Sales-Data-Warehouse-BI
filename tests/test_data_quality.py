"""Unit tests for data quality checks and reconciliation reporting."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data_quality import run_data_quality_checks
from src.transform import (
    TransformationResult,
    build_dim_date,
    transform_customers,
    transform_products,
    transform_sales,
    transform_stores,
)


def test_run_data_quality_checks_passes_reconciliation(tmp_path: Path) -> None:
    customers, rej_cust, _ = transform_customers(
        pd.DataFrame(
            [
                {
                    "CustomerID": "CUST-0001",
                    "CustomerName": "Rohan Gupta",
                    "Email": "r@example.com",
                    "Segment": "Corporate",
                    "City": "Mumbai",
                    "State": "Maharashtra",
                    "Region": "West",
                    "JoinDate": "2024-01-10",
                }
            ]
        )
    )
    products, rej_prod, _, _ = transform_products(
        pd.DataFrame(
            [
                {
                    "ProductID": "PROD-0001",
                    "ProductName": "Laptop Stand",
                    "Category": "Electronics",
                    "SubCategory": "Accessories",
                    "Brand": "VoltTech",
                    "UnitCost": "12.00",
                    "ListPrice": "25.00",
                }
            ]
        )
    )
    stores = transform_stores(
        pd.DataFrame(
            [
                {
                    "StoreID": "STR-001",
                    "StoreName": "West Metro",
                    "StoreType": "Superstore",
                    "City": "Mumbai",
                    "State": "Maharashtra",
                    "Region": "West",
                    "OpenDate": "2021-02-10",
                }
            ]
        )
    )
    raw_sales = pd.DataFrame(
        [
            {
                "OrderID": "ORD-10",
                "LineNumber": "1",
                "OrderDate": "2025-06-01",
                "CustomerID": "CUST-0001",
                "ProductID": "PROD-0001",
                "StoreID": "STR-001",
                "Quantity": "3",
                "UnitPrice": "25.00",
                "Discount": "0.00",
            },
            {
                "OrderID": "ORD-11",
                "LineNumber": "1",
                "OrderDate": "2025-06-02",
                "CustomerID": "",
                "ProductID": "PROD-0001",
                "StoreID": "STR-001",
                "Quantity": "1",
                "UnitPrice": "25.00",
                "Discount": "0.00",
            },
        ]
    )

    clean_sales, rejected_sales, stats = transform_sales(raw_sales, customers, products, stores)
    dim_date = build_dim_date(clean_sales["OrderDate"])

    result = TransformationResult(
        customers=customers,
        products=products,
        stores=stores,
        dim_date=dim_date,
        sales=clean_sales,
        rejected_customers=rej_cust,
        rejected_products=rej_prod,
        rejected_sales=rejected_sales,
        stats=stats,
    )

    report_df = run_data_quality_checks(result, output_dir=tmp_path)
    report_file = tmp_path / "data_quality_report.csv"

    assert report_file.exists()
    assert len(report_df) == 7

    statuses = dict(zip(report_df["ValidationName"], report_df["ValidationStatus"]))
    assert statuses["Missing-value validation"] == "WARN"
    assert statuses["Duplicate-record detection"] == "PASS"
    assert statuses["Invalid quantity validation"] == "PASS"
    assert statuses["Invalid price validation"] == "PASS"
    assert statuses["Foreign-key validation"] == "PASS"
    assert statuses["Revenue calculation validation"] == "PASS"
    assert statuses["Source-to-target row-count reconciliation"] == "PASS"
