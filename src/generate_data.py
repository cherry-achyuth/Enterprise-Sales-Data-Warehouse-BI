"""Generate a realistic synthetic retail sales dataset with controlled defects."""

from __future__ import annotations

import argparse
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from src.config import RAW_DATA_DIR, ensure_directories, setup_logging

FIRST_NAMES = [
    "Aarav", "Priya", "Rohan", "Ananya", "Vikram", "Neha", "Karthik", "Sneha",
    "Arjun", "Meera", "Siddharth", "Divya", "Rahul", "Kavya", "Aditya", "Pooja",
    "Nikhil", "Riya", "Varun", "Ishita", "Suresh", "Lakshmi", "Manish", "Shreya",
]
LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Gupta", "Mehta",
    "Singh", "Kumar", "Joshi", "Rao", "Das", "Kulkarni", "Bhat", "Malhotra",
]
SEGMENTS = ["Consumer", "Corporate", "Home Office"]
REGION_CITIES = {
    "North": [("Delhi", "Delhi"), ("Gurugram", "Haryana"), ("Jaipur", "Rajasthan"), ("Lucknow", "Uttar Pradesh")],
    "South": [("Bengaluru", "Karnataka"), ("Chennai", "Tamil Nadu"), ("Hyderabad", "Telangana"), ("Kochi", "Kerala")],
    "East": [("Kolkata", "West Bengal"), ("Bhubaneswar", "Odisha"), ("Patna", "Bihar"), ("Guwahati", "Assam")],
    "West": [("Mumbai", "Maharashtra"), ("Pune", "Maharashtra"), ("Ahmedabad", "Gujarat"), ("Surat", "Gujarat")],
}

PRODUCT_CATALOG = {
    "Electronics": {
        "SubCategories": ["Accessories", "Audio", "Computers", "Monitors"],
        "Brands": ["VoltTech", "SoundCore", "ApexCompute", "VisionPro"],
        "Items": [
            "Wireless Mouse", "Mechanical Keyboard", "USB-C Hub", "Noise Cancelling Headphones",
            "Bluetooth Speaker", "27-Inch IPS Monitor", "Laptop Stand", "Webcam HD",
            "Portable SSD 1TB", "Ergonomic Mouse", "Gaming Headset", "Smart Desk Lamp",
            "Docking Station",
        ],
        "CostRange": (18.0, 280.0),
    },
    "Furniture": {
        "SubCategories": ["Chairs", "Desks", "Bookcases", "Tables"],
        "Brands": ["OakCraft", "ErgoSpace", "UrbanLiving", "ComfortLine"],
        "Items": [
            "Ergonomic Office Chair", "Standing Desk Frame", "Wooden Bookcase", "Conference Table",
            "Mesh Task Chair", "Folding Study Desk", "Filing Cabinet", "Monitor Riser Shelf",
            "Executive Leather Chair", "Corner Computer Desk", "Reception Side Table", "Storage Credenza",
        ],
        "CostRange": (45.0, 320.0),
    },
    "Office Supplies": {
        "SubCategories": ["Paper", "Binders", "Storage", "Art"],
        "Brands": ["ClearNote", "DeskMate", "ProFile", "PaperPlus"],
        "Items": [
            "A4 Copy Paper Ream", "Heavy Duty Binder", "Gel Pen Pack", "Desk Organizer Tray",
            "Whiteboard Marker Set", "Archival Storage Box", "Sticky Notes Cube", "Thermal Label Roll",
            "Acrylic Pen Holder", "Clipboard Set", " Laminating Pouches", "Shredder Oil Pack",
            "Stapler & Pins Kit",
        ],
        "CostRange": (4.0, 38.0),
    },
    "Apparel": {
        "SubCategories": ["Workwear", "Outerwear", "Footwear", "Bags"],
        "Brands": ["NorthPeak", "MetroWear", "TrailGear", "ClassicThread"],
        "Items": [
            "Corporate Polo Shirt", "Laptop Backpack", "All-Weather Jacket", "Formal Cotton Shirt",
            "Canvas Messenger Bag", "Casual Sneakers", "Merino Knit Sweater", "Travel Duffel Bag",
            "Chino Trousers", "Structured Blazer", "Waterproof Tote", "Leather Belt",
        ],
        "CostRange": (12.0, 95.0),
    },
}

MESSY_CATEGORIES = {
    "Electronics": ["electronics", "ELECTRONICS", "Elec.", "Electronics "],
    "Furniture": ["furniture", "FURNITURE", "Furn.", " furniture"],
    "Office Supplies": ["office supplies", "Office-Supplies", "OFFICE SUPPLIES", "Office  Supplies"],
    "Apparel": ["apparel", "APPAREL", "Apparel ", "apparel & wear"],
}


def generate_customers(rng: random.Random, count: int = 500) -> pd.DataFrame:
    """Generate synthetic customers with controlled missing values and duplicates."""
    rows = []
    start_join = date(2022, 1, 1)
    for i in range(1, count + 1):
        cid = f"CUST-{i:04d}"
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        region = rng.choice(list(REGION_CITIES.keys()))
        city, state = rng.choice(REGION_CITIES[region])
        segment = rng.choice(SEGMENTS)
        email = f"{name.lower().replace(' ', '.')}.{i}@retailmail.com"
        join_date = (start_join + timedelta(days=rng.randint(0, 1000))).isoformat()
        rows.append(
            {
                "CustomerID": cid,
                "CustomerName": name,
                "Email": email,
                "Segment": segment,
                "City": city,
                "State": state,
                "Region": region,
                "JoinDate": join_date,
            }
        )

    # Inject minor controlled issues: missing emails and missing segments
    for idx in rng.sample(range(count), 10):
        rows[idx]["Email"] = ""
    for idx in rng.sample(range(count), 4):
        rows[idx]["Segment"] = ""
    # Inject 4 exact duplicate customer records
    for idx in [5, 42, 110, 250]:
        rows.append(dict(rows[idx]))

    return pd.DataFrame(rows)


def generate_products(rng: random.Random, count: int = 50) -> pd.DataFrame:
    """Generate 50 synthetic products with controlled inconsistent category labels."""
    rows = []
    categories = list(PRODUCT_CATALOG.keys())
    idx = 1
    while len(rows) < count:
        cat = categories[(idx - 1) % len(categories)]
        spec = PRODUCT_CATALOG[cat]
        item_name = spec["Items"][(idx // len(categories)) % len(spec["Items"])].strip()
        brand = rng.choice(spec["Brands"])
        subcat = rng.choice(spec["SubCategories"])
        cost = round(rng.uniform(*spec["CostRange"]), 2)
        markup = rng.uniform(1.28, 1.75)
        price = round(cost * markup, 2)
        raw_cat = cat
        if idx % 5 == 0:
            raw_cat = rng.choice(MESSY_CATEGORIES[cat])
        rows.append(
            {
                "ProductID": f"PROD-{idx:04d}",
                "ProductName": f"{brand} {item_name}",
                "Category": raw_cat,
                "SubCategory": subcat,
                "Brand": brand,
                "UnitCost": cost,
                "ListPrice": price,
            }
        )
        idx += 1

    # Inject 2 exact duplicate product rows
    rows.append(dict(rows[3]))
    rows.append(dict(rows[17]))
    return pd.DataFrame(rows)


def generate_stores(rng: random.Random) -> pd.DataFrame:
    """Generate 5 retail stores across regions."""
    stores = [
        ("STR-001", "North Flagship Delhi", "Flagship", "Delhi", "Delhi", "North", "2020-03-15"),
        ("STR-002", "South Hub Bengaluru", "Flagship", "Bengaluru", "Karnataka", "South", "2020-07-01"),
        ("STR-003", "West Metro Mumbai", "Superstore", "Mumbai", "Maharashtra", "West", "2021-02-10"),
        ("STR-004", "East Express Kolkata", "Express", "Kolkata", "West Bengal", "East", "2021-11-20"),
        ("STR-005", "West Tech Pune", "Standard", "Pune", "Maharashtra", "West", "2022-05-12"),
    ]
    return pd.DataFrame(
        stores,
        columns=["StoreID", "StoreName", "StoreType", "City", "State", "Region", "OpenDate"],
    )


def generate_sales(
    rng: random.Random,
    customers_df: pd.DataFrame,
    products_df: pd.DataFrame,
    stores_df: pd.DataFrame,
    target_rows: int = 15000,
) -> pd.DataFrame:
    """Generate ~15,000 sales line items across 15 months with controlled data-quality defects."""
    customer_ids = customers_df["CustomerID"].unique().tolist()
    product_lookup = products_df.drop_duplicates(subset=["ProductID"]).set_index("ProductID").to_dict("index")
    product_ids = list(product_lookup.keys())
    store_ids = stores_df["StoreID"].unique().tolist()

    start_date = date(2025, 1, 1)
    total_days = 455  # 15 months (2025-01-01 to 2026-03-31)

    rows = []
    order_seq = 10001
    while len(rows) < target_rows:
        order_id = f"ORD-{order_seq:06d}"
        order_seq += 1
        order_date = (start_date + timedelta(days=rng.randint(0, total_days - 1))).isoformat()
        cust_id = rng.choice(customer_ids)
        store_id = rng.choice(store_ids)
        lines_in_order = rng.choices([1, 2, 3], weights=[0.60, 0.28, 0.12], k=1)[0]
        chosen_products = rng.sample(product_ids, k=lines_in_order)

        for line_num, prod_id in enumerate(chosen_products, start=1):
            list_price = float(product_lookup[prod_id]["ListPrice"])
            qty = rng.choices([1, 2, 3, 4, 5, 6], weights=[0.40, 0.25, 0.15, 0.10, 0.06, 0.04], k=1)[0]
            discount_rate = rng.choices([0.0, 0.05, 0.10, 0.15], weights=[0.60, 0.20, 0.12, 0.08], k=1)[0]
            discount = round(qty * list_price * discount_rate, 2)
            rows.append(
                {
                    "OrderID": order_id,
                    "LineNumber": line_num,
                    "OrderDate": order_date,
                    "CustomerID": cust_id,
                    "ProductID": prod_id,
                    "StoreID": store_id,
                    "Quantity": qty,
                    "UnitPrice": list_price,
                    "Discount": discount,
                }
            )
            if len(rows) >= target_rows:
                break

    # Inject controlled data-quality defects (~210 rows)
    # 1. Exact duplicate rows (45 rows)
    dup_indices = rng.sample(range(len(rows)), 45)
    for idx in dup_indices:
        rows.append(dict(rows[idx]))

    # 2. Invalid quantities: zero or negative (35 rows)
    for idx in rng.sample(range(target_rows), 35):
        rows[idx]["Quantity"] = rng.choice([0, -1, -3, -5])

    # 3. Invalid unit prices: zero or negative (25 rows)
    for idx in rng.sample(range(target_rows), 25):
        rows[idx]["UnitPrice"] = rng.choice([0.0, -12.50, -45.00])

    # 4. Invalid product references (30 rows)
    for idx in rng.sample(range(target_rows), 30):
        rows[idx]["ProductID"] = rng.choice(["PROD-9991", "PROD-9992", "PROD-UNKNOWN"])

    # 5. Invalid customer references (20 rows)
    for idx in rng.sample(range(target_rows), 20):
        rows[idx]["CustomerID"] = rng.choice(["CUST-9991", "CUST-9999"])

    # 6. Invalid store references (15 rows)
    for idx in rng.sample(range(target_rows), 15):
        rows[idx]["StoreID"] = "STR-999"

    # 7. Missing critical values (25 rows)
    for idx in rng.sample(range(target_rows), 15):
        rows[idx]["CustomerID"] = ""
    for idx in rng.sample(range(target_rows), 10):
        rows[idx]["OrderDate"] = ""

    # 8. Invalid date strings (15 rows)
    for idx in rng.sample(range(target_rows), 15):
        rows[idx]["OrderDate"] = "2025-13-45"

    # 9. Excessive discount causing non-positive revenue (10 rows)
    for idx in rng.sample(range(target_rows), 10):
        rows[idx]["Discount"] = round(float(rows[idx]["Quantity"]) * float(rows[idx]["UnitPrice"]) + 25.0, 2)

    rng.shuffle(rows)
    return pd.DataFrame(rows)


def generate_all(output_dir: Path = RAW_DATA_DIR, force: bool = False, seed: int = 42) -> dict[str, int]:
    """Generate raw CSV source files if missing or if force=True."""
    ensure_directories()
    logger = setup_logging()
    expected_files = [
        output_dir / "customers.csv",
        output_dir / "products.csv",
        output_dir / "stores.csv",
        output_dir / "sales.csv",
    ]

    if not force and all(p.exists() for p in expected_files):
        counts = {p.stem: len(pd.read_csv(p)) for p in expected_files}
        logger.info("Raw CSV files already exist in %s; preserving raw originals: %s", output_dir, counts)
        return counts

    rng = random.Random(seed)
    customers_df = generate_customers(rng, count=500)
    products_df = generate_products(rng, count=50)
    stores_df = generate_stores(rng)
    sales_df = generate_sales(rng, customers_df, products_df, stores_df, target_rows=15000)

    customers_df.to_csv(output_dir / "customers.csv", index=False)
    products_df.to_csv(output_dir / "products.csv", index=False)
    stores_df.to_csv(output_dir / "stores.csv", index=False)
    sales_df.to_csv(output_dir / "sales.csv", index=False)

    counts = {
        "customers": len(customers_df),
        "products": len(products_df),
        "stores": len(stores_df),
        "sales": len(sales_df),
    }
    logger.info("Generated synthetic raw datasets in %s: %s", output_dir, counts)
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate synthetic retail CSV datasets.")
    parser.add_argument("--force", action="store_true", help="Overwrite existing raw CSV files.")
    args = parser.parse_args()
    result = generate_all(force=args.force)
    print("Raw dataset row counts:", result)
