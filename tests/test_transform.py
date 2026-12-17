"""Unit tests for data cleaning, standardization, and rejection logic."""

from __future__ import annotations

import pandas as pd

from src.transform import (
    build_dim_date,
    standardize_category,
    transform_customers,
    transform_products,
    transform_sales,
    transform_stores,
)


def test_standardize_category_variants() -> None:
    assert standardize_category("electronics") == "Electronics"
    assert standardize_category("Elec.") == "Electronics"
    assert standardize_category("office-supplies") == "Office Supplies"
    assert standardize_category("Office  Supplies") == "Office Supplies"
    assert standardize_category("Furn.") == "Furniture"
    assert standardize_category("apparel & wear") == "Apparel"
    assert standardize_category("") == "Uncategorized"


def test_transform_customers_deduplicates_and_imputes() -> None:
    raw = pd.DataFrame(
        [
            {
                "CustomerID": "CUST-0001",
                "CustomerName": " Aarav Sharma ",
                "Email": "",
                "Segment": "",
                "City": "Delhi",
                "State": "Delhi",
                "Region": "North",
                "JoinDate": "2024-01-15",
            },
            {
                "CustomerID": "CUST-0001",
                "CustomerName": "Aarav Sharma",
                "Email": "a@b.com",
                "Segment": "Corporate",
                "City": "Delhi",
                "State": "Delhi",
                "Region": "North",
                "JoinDate": "2024-01-15",
            },
            {
                "CustomerID": "",
                "CustomerName": "Missing ID",
                "Email": "x@y.com",
                "Segment": "Consumer",
                "City": "Pune",
                "State": "Maharashtra",
                "Region": "West",
                "JoinDate": "2024-02-01",
            },
        ]
    )

    clean, rejected, dup_count = transform_customers(raw)
    assert len(clean) == 1
    assert dup_count == 1
    assert len(rejected) == 2
    assert clean.loc[0, "CustomerName"] == "Aarav Sharma"
    assert clean.loc[0, "Email"] == "unknown@retailmail.com"
    assert clean.loc[0, "Segment"] == "Consumer"


def test_transform_products_standardizes_and_rejects_bad_price() -> None:
    raw = pd.DataFrame(
        [
            {
                "ProductID": "PROD-0001",
                "ProductName": "Wireless Mouse",
                "Category": "Elec.",
                "SubCategory": "Accessories",
                "Brand": "VoltTech",
                "UnitCost": "15.00",
                "ListPrice": "25.00",
            },
            {
                "ProductID": "PROD-0002",
                "ProductName": "Broken Item",
                "Category": "furniture",
                "SubCategory": "Chairs",
                "Brand": "OakCraft",
                "UnitCost": "10.00",
                "ListPrice": "-5.00",
            },
        ]
    )

    clean, rejected, dup_count, std_count = transform_products(raw)
    assert len(clean) == 1
    assert len(rejected) == 1
    assert dup_count == 0
    assert std_count == 2
    assert clean.loc[0, "Category"] == "Electronics"


def test_transform_sales_quarantines_defects_and_computes_metrics() -> None:
    customers = pd.DataFrame(
        [
            {
                "CustomerID": "CUST-0001",
                "CustomerName": "Priya Nair",
                "Email": "p@example.com",
                "Segment": "Consumer",
                "City": "Kochi",
                "State": "Kerala",
                "Region": "South",
                "JoinDate": "2023-01-01",
            }
        ]
    )
    products = pd.DataFrame(
        [
            {
                "ProductID": "PROD-0001",
                "ProductName": "Desk Lamp",
                "Category": "Electronics",
                "SubCategory": "Accessories",
                "Brand": "VoltTech",
                "UnitCost": 20.00,
                "ListPrice": 35.00,
            }
        ]
    )
    stores = transform_stores(
        pd.DataFrame(
            [
                {
                    "StoreID": "STR-001",
                    "StoreName": "South Hub",
                    "StoreType": "Flagship",
                    "City": "Bengaluru",
                    "State": "Karnataka",
                    "Region": "South",
                    "OpenDate": "2021-01-01",
                }
            ]
        )
    )

    raw_sales = pd.DataFrame(
        [
            # Valid row
            {
                "OrderID": "ORD-1",
                "LineNumber": "1",
                "OrderDate": "2025-05-10",
                "CustomerID": "CUST-0001",
                "ProductID": "PROD-0001",
                "StoreID": "STR-001",
                "Quantity": "2",
                "UnitPrice": "35.00",
                "Discount": "5.00",
            },
            # Exact duplicate of valid row
            {
                "OrderID": "ORD-1",
                "LineNumber": "1",
                "OrderDate": "2025-05-10",
                "CustomerID": "CUST-0001",
                "ProductID": "PROD-0001",
                "StoreID": "STR-001",
                "Quantity": "2",
                "UnitPrice": "35.00",
                "Discount": "5.00",
            },
            # Invalid quantity
            {
                "OrderID": "ORD-2",
                "LineNumber": "1",
                "OrderDate": "2025-05-11",
                "CustomerID": "CUST-0001",
                "ProductID": "PROD-0001",
                "StoreID": "STR-001",
                "Quantity": "-2",
                "UnitPrice": "35.00",
                "Discount": "0.00",
            },
            # Invalid product reference
            {
                "OrderID": "ORD-3",
                "LineNumber": "1",
                "OrderDate": "2025-05-12",
                "CustomerID": "CUST-0001",
                "ProductID": "PROD-9999",
                "StoreID": "STR-001",
                "Quantity": "1",
                "UnitPrice": "35.00",
                "Discount": "0.00",
            },
            # Invalid date
            {
                "OrderID": "ORD-4",
                "LineNumber": "1",
                "OrderDate": "2025-13-45",
                "CustomerID": "CUST-0001",
                "ProductID": "PROD-0001",
                "StoreID": "STR-001",
                "Quantity": "1",
                "UnitPrice": "35.00",
                "Discount": "0.00",
            },
        ]
    )

    clean, rejected, stats = transform_sales(raw_sales, customers, products, stores)
    assert len(clean) == 1
    assert len(rejected) == 4
    assert stats.raw_sales_count == 5
    assert stats.duplicate_sales_count == 1
    assert stats.invalid_quantity_count == 1
    assert stats.invalid_fk_count == 1
    assert stats.invalid_date_count == 1

    # Revenue = 2 * 35 - 5 = 65.00; Cost = 2 * 20 = 40.00; Profit = 25.00
    assert clean.loc[0, "Revenue"] == 65.00
    assert clean.loc[0, "Cost"] == 40.00
    assert clean.loc[0, "Profit"] == 25.00


def test_build_dim_date_covers_full_year() -> None:
    dim_date = build_dim_date(pd.Series(["2025-03-15"]))
    assert len(dim_date) == 365
    assert dim_date["DateKey"].min() == 20250101
    assert dim_date["DateKey"].max() == 20251231
