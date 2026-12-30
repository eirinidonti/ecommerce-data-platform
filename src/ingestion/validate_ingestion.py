
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import URL

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

load_dotenv(PROJECT_ROOT / ".env")

CSV_FILES = {
    "olist_customers_dataset.csv": "customers",
    "olist_geolocation_dataset.csv": "geolocation",
    "olist_orders_dataset.csv": "orders",
    "olist_order_items_dataset.csv": "order_items",
    "olist_order_payments_dataset.csv": "order_payments",
    "olist_order_reviews_dataset.csv": "order_reviews",
    "olist_products_dataset.csv": "products",
    "olist_sellers_dataset.csv": "sellers",
    "product_category_name_translation.csv": "category_translation",
}

SCHEMA_NAME = "staging"
CHUNK_SIZE = 50_000


def create_db_engine():
    """Create a PostgreSQL engine using credentials from .env."""
    required_vars = ["DB_USER", "DB_PASSWORD", "DB_HOST", "DB_NAME"]

    missing_vars = [
        variable for variable in required_vars
        if not os.getenv(variable)
    ]

    if missing_vars:
        raise ValueError(
            f"Missing database environment variables: {', '.join(missing_vars)}"
        )
    connection_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME"),
    )
    return create_engine(connection_url)


def validate_table(engine, filename, table_name):
    file_path = RAW_DATA_DIR / filename

    # Read only the CSV header first; this avoids loading the full file.
    source_columns = pd.read_csv(file_path, nrows=0).columns.tolist()

    inspector = inspect(engine)
    database_columns = [
        column["name"]
        for column in inspector.get_columns(
            table_name, schema=SCHEMA_NAME
        )
    ]

    if source_columns != database_columns:
        print(f"FAIL - Column mismatch: {table_name}")
        print(f"CSV columns: {source_columns}")
        print(f"DB columns:  {database_columns}")
        return False

    # Compare null counts column by column, using bounded memory.
    source_nulls = {column: 0 for column in source_columns}

    for chunk in pd.read_csv(
        file_path,
        chunksize=CHUNK_SIZE,
        dtype=str,
        keep_default_na=False,
    ):
        for column in source_columns:
            source_nulls[column] += int(chunk[column].isna().sum() + chunk[column].eq("").sum())

    quoted_columns = ", ".join(
        f'"{column}"' for column in database_columns
    )
    query = (
        f'SELECT {quoted_columns} '
        f'FROM "{SCHEMA_NAME}"."{table_name}"'
    )

    database_nulls = {column: 0 for column in database_columns}

    # Read database rows in batches rather than loading the full table.
    with engine.connect() as connection:
        for chunk in pd.read_sql_query(
            query, connection, chunksize=CHUNK_SIZE
        ):
            for column in database_columns:
                database_nulls[column] += int(chunk[column].isna().sum() + chunk[column].eq("").sum())

    if source_nulls != database_nulls:
        print(f"FAIL - Null count mismatch: {table_name}")
        for column in source_columns:
            if source_nulls[column] != database_nulls[column]:
                print(
                    f"  {column}: CSV={source_nulls[column]}, "
                    f"DB={database_nulls[column]}"
                )
        return False

    print(f"PASS - {table_name}: columns and null counts match.")
    return True


def main():
    """Validate the ingested staging tables against their source CSV files."""
    engine = create_db_engine()
    results = []

    try:
        for filename, table_name in CSV_FILES.items():
            results.append(
                validate_table(engine, filename, table_name)
            )

        print(f"\nValidation passed: {sum(results)}/{len(results)} tables.")

        if not all(results):
            raise SystemExit("Some ingestion validation checks failed.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
