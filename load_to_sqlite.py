"""
Utility script to load the synthetic e-commerce CSV datasets into a SQLite DB.
"""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Sequence, Tuple

WORKSPACE = Path(__file__).parent
DB_PATH = WORKSPACE / "ecommerce.db"

TABLE_SPECS: Dict[str, Dict[str, Any]] = {
    "customers": {
        "csv": WORKSPACE / "customers.csv",
        "columns": [
            ("customer_id", "TEXT PRIMARY KEY"),
            ("first_name", "TEXT"),
            ("last_name", "TEXT"),
            ("email", "TEXT"),
            ("city", "TEXT"),
            ("state", "TEXT"),
            ("signup_date", "TEXT"),
            ("loyalty_tier", "TEXT"),
        ],
        "conversions": {},
    },
    "products": {
        "csv": WORKSPACE / "products.csv",
        "columns": [
            ("product_id", "TEXT PRIMARY KEY"),
            ("name", "TEXT"),
            ("category", "TEXT"),
            ("price", "REAL"),
            ("stock_qty", "INTEGER"),
        ],
        "conversions": {"price": float, "stock_qty": int},
    },
    "orders": {
        "csv": WORKSPACE / "orders.csv",
        "columns": [
            ("order_id", "TEXT PRIMARY KEY"),
            ("customer_id", "TEXT REFERENCES customers(customer_id)"),
            ("order_date", "TEXT"),
            ("order_status", "TEXT"),
            ("total_amount", "REAL"),
            ("shipping_method", "TEXT"),
        ],
        "conversions": {"total_amount": float},
    },
    "order_items": {
        "csv": WORKSPACE / "order_items.csv",
        "columns": [
            ("order_item_id", "TEXT PRIMARY KEY"),
            ("order_id", "TEXT REFERENCES orders(order_id)"),
            ("product_id", "TEXT REFERENCES products(product_id)"),
            ("quantity", "INTEGER"),
            ("unit_price", "REAL"),
            ("line_total", "REAL"),
        ],
        "conversions": {
            "quantity": int,
            "unit_price": float,
            "line_total": float,
        },
    },
    "payments": {
        "csv": WORKSPACE / "payments.csv",
        "columns": [
            ("payment_id", "TEXT PRIMARY KEY"),
            ("order_id", "TEXT REFERENCES orders(order_id)"),
            ("payment_date", "TEXT"),
            ("payment_method", "TEXT"),
            ("amount", "REAL"),
            ("payment_status", "TEXT"),
            ("transaction_id", "TEXT"),
        ],
        "conversions": {"amount": float},
    },
}


def ensure_files_exist() -> None:
    missing = [spec["csv"] for spec in TABLE_SPECS.values() if not spec["csv"].exists()]
    if missing:
        joined = "\n".join(str(path) for path in missing)
        raise FileNotFoundError(f"Missing CSV files:\n{joined}")


def create_tables(cursor: sqlite3.Cursor) -> None:
    for table, spec in TABLE_SPECS.items():
        column_defs = ", ".join(f"{name} {definition}" for name, definition in spec["columns"])
        cursor.execute(f"DROP TABLE IF EXISTS {table}")
        cursor.execute(f"CREATE TABLE {table} ({column_defs})")


def convert_row(row: Dict[str, str], conversions: Dict[str, Callable[[str], Any]]) -> List[Any]:
    converted: List[Any] = []
    for column_name in row:
        value = row[column_name]
        if value == "":
            converted.append(None)
            continue
        converter = conversions.get(column_name)
        converted.append(converter(value) if converter else value)
    return converted


def load_table(cursor: sqlite3.Cursor, table: str, spec: Dict[str, Any]) -> None:
    csv_path: Path = spec["csv"]
    conversions: Dict[str, Callable[[str], Any]] = spec["conversions"]
    column_names = [name for name, _ in spec["columns"]]
    placeholders = ", ".join("?" for _ in column_names)
    insert_sql = f"INSERT INTO {table} ({', '.join(column_names)}) VALUES ({placeholders})"

    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = []
        for row in reader:
            ordered_row = {col: row[col] for col in column_names}
            rows.append(convert_row(ordered_row, conversions))
        cursor.executemany(insert_sql, rows)


def main() -> None:
    ensure_files_exist()
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        cursor = connection.cursor()
        create_tables(cursor)
        for table_name, spec in TABLE_SPECS.items():
            load_table(cursor, table_name, spec)
        connection.commit()
    print(f"Loaded data into {DB_PATH}")


if __name__ == "__main__":
    main()


