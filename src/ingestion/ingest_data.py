
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# Resolve project paths independently of the terminal's working directory.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"

# Load database credentials from the project's local .env file.
load_dotenv(PROJECT_ROOT / ".env")

# Define the source files and their corresponding staging table names.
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
    """Create a PostgreSQL connection using credentials from .env."""
    connection_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME"),
    )

    return create_engine(connection_url)


def create_staging_schema(engine):
    """Create the staging schema if it does not already exist."""
    with engine.begin() as connection:
        connection.execute(
            text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA_NAME}")
        )


def load_csv_to_staging(engine, filename, table_name):
    """Load a CSV into staging in chunks, replacing its previous contents."""
    file_path = RAW_DATA_DIR / filename

    if not file_path.is_file():
        raise FileNotFoundError(f"Source CSV not found: {file_path}")

    print(f"\nLoading {filename} into {SCHEMA_NAME}.{table_name}...")

    total_rows = 0
    first_chunk = True

    # Read and load smaller batches to limit memory usage.
    for chunk in pd.read_csv(file_path, chunksize=CHUNK_SIZE):
        chunk.to_sql(
            name=table_name,
            con=engine,
            schema=SCHEMA_NAME,
            if_exists="replace" if first_chunk else "append",
            index=False,
            chunksize=1_000,
        )

        total_rows += len(chunk)
        first_chunk = False

    print(f"Loaded {total_rows:,} rows into {table_name}.")


def main():
    engine = create_db_engine()

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        create_staging_schema(engine)

        for filename, table_name in CSV_FILES.items():
            load_csv_to_staging(engine, filename, table_name)

        print("\nAll CSV files loaded successfully.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
