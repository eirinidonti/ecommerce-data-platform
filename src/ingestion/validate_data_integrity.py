
import hashlib
import json
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

load_dotenv(PROJECT_ROOT / ".env")

SCHEMA_NAME = "staging"
CHUNK_SIZE = 50_000

# Start with one table before expanding the check to all nine.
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


def create_db_engine():
    """Create a database engine using credentials from .env."""
    connection_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME"),
    )
    return create_engine(connection_url)


def normalize_value(value):
    """Represent missing values consistently before hashing."""
    if pd.isna(value):
        return None

    # CSV values are read as strings to avoid inconsistent type inference.
    return str(value)


def row_hash(row):
    """Create a stable hash for one normalized row."""
    normalized = [normalize_value(value) for value in row]

    serialized = json.dumps(
        normalized,
        ensure_ascii=False,
        separators=(",", ":"),
    )

    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def count_csv_hashes(file_path):
    """Count each row hash in the source CSV, preserving duplicates."""
    counts = {}

    for chunk in pd.read_csv(
        file_path,
        dtype=str,
        keep_default_na=False,
        chunksize=CHUNK_SIZE,
    ):
        for row in chunk.itertuples(index=False, name=None):
            digest = row_hash(row)
            counts[digest] = counts.get(digest, 0) + 1

    return counts


def count_database_hashes(engine, table_name, columns):
    """Count each row hash returned by PostgreSQL."""
    quoted_columns = ", ".join(f'"{column}"' for column in columns)

    query = text(
        f'SELECT {quoted_columns} '
        f'FROM "{SCHEMA_NAME}"."{table_name}"'
    )

    counts = {}

    with engine.connect() as connection:
        result = connection.execution_options(
            stream_results=True
        ).execute(query)

        while True:
            rows = result.fetchmany(CHUNK_SIZE)
            if not rows:
                break

            for row in rows:
                digest = row_hash(row)
                counts[digest] = counts.get(digest, 0) + 1

    return counts


def validate_table(engine, filename, table_name):
    """Compare source and database row-hash frequencies."""
    file_path = RAW_DATA_DIR / filename

    print(f"\nChecking {table_name}...")

    source_columns = pd.read_csv(
        file_path, nrows=0
    ).columns.tolist()

    with engine.connect() as connection:
        database_columns = [
            row[0]
            for row in connection.execute(
                text(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = :schema
                      AND table_name = :table
                    ORDER BY ordinal_position
                    """
                ),
                {"schema": SCHEMA_NAME, "table": table_name},
            )
        ]

    if source_columns != database_columns:
        print("FAIL: Column names or order differ.")
        return False

    source_hashes = count_csv_hashes(file_path)
    database_hashes = count_database_hashes(
        engine, table_name, database_columns
    )

    if source_hashes == database_hashes:
        print("PASS: Row contents match, including duplicate counts.")
        return True

    print("FAIL: Differences detected in row contents.")
    print(f"Distinct source row hashes: {len(source_hashes):,}")
    print(f"Distinct database row hashes: {len(database_hashes):,}")

    return False

def inspect_customer_rows(engine):
    file_path = RAW_DATA_DIR / "olist_customers_dataset.csv"

    source = pd.read_csv(
        file_path,
        dtype=str,
        keep_default_na=False,
        nrows=5,
    )

    query = text("""
        SELECT *
        FROM staging.customers
        LIMIT 5
    """)

    with engine.connect() as connection:
        database = pd.read_sql_query(query, connection)

    print("\nCSV sample:")
    print(source.to_string(index=False))

    print("\nPostgreSQL sample:")
    print(database.to_string(index=False))

    print("\nCSV data types:")
    print(source.dtypes)

    print("\nPostgreSQL data types:")
    print(database.dtypes)


def main():
    engine = create_db_engine()
    results = []
    
    inspect_customer_rows(engine)

    try:
        for filename, table_name in CSV_FILES.items():
            results.append(
                validate_table(engine, filename, table_name)
            )

        passed = sum(results)
        print(f"\nIntegrity validation: {passed}/{len(results)} passed.")

        if not all(results):
            raise SystemExit("Integrity validation failed.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
