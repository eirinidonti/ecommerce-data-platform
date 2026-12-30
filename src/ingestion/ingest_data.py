
import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import Text, create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError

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


def validate_source_files():
    """Check that all required CSV files exist before ingestion."""
    missing_files = [
        filename
        for filename in CSV_FILES
        if not (RAW_DATA_DIR / filename).is_file()
    ]

    if missing_files:
        missing_list = "\n".join(
            f"- {filename}" for filename in missing_files
        )
        raise FileNotFoundError(
            f"Missing required source files:\n{missing_list}"
        )

    print(f"Source validation successful: {len(CSV_FILES)} files found.")


def create_db_engine():
    """Create a PostgreSQL connection using credentials from .env."""
    required_variables = [
        "DB_USER",
        "DB_PASSWORD",
        "DB_HOST",
        "DB_NAME",
    ]

    missing_variables = [
        variable
        for variable in required_variables
        if not os.getenv(variable)
    ]

    if missing_variables:
        raise ValueError(
            "Missing required database environment variables: "
            + ", ".join(missing_variables)
        )

    try:
        port = int(os.getenv("DB_PORT", "5432"))
    except ValueError as exc:
        raise ValueError("DB_PORT must be a valid integer.") from exc

    connection_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=port,
        database=os.getenv("DB_NAME"),
    )

    return create_engine(connection_url)


def create_staging_schema(engine):
    """Create the staging schema if it does not already exist."""
    with engine.begin() as connection:
        connection.execute(
            text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA_NAME}")
        )


def validate_row_count(engine, table_name, expected_rows):
    """Verify that the staging table contains the expected number of rows."""
    query = text(
        f'SELECT COUNT(*) FROM "{SCHEMA_NAME}"."{table_name}"'
    )

    with engine.connect() as connection:
        actual_rows = connection.execute(query).scalar_one()

    if actual_rows != expected_rows:
        raise ValueError(
            f"Row count mismatch for {table_name}: "
            f"expected {expected_rows:,}, found {actual_rows:,}."
        )

    print(f"Row count validation passed: {table_name} ({actual_rows:,} rows).")


def load_csv_to_staging(engine, filename, table_name):
    """Load a CSV into a temporary table and publish it after success."""
    file_path = RAW_DATA_DIR / filename
    temp_table = f"{table_name}__load"

    if not file_path.is_file():
        raise FileNotFoundError(f"Source CSV not found: {file_path}")

    print(f"\nLoading {filename} into {SCHEMA_NAME}.{table_name}...")

    total_rows = 0
    first_chunk = True

    try:
        # Load each batch into a temporary table.
        for chunk in pd.read_csv(
            file_path,
            chunksize=CHUNK_SIZE,
            dtype=str,
            keep_default_na=False,
        ):
            chunk.to_sql(
                name=temp_table,
                con=engine,
                schema=SCHEMA_NAME,
                if_exists="replace" if first_chunk else "append",
                index=False,
                chunksize=1_000,
                dtype={column: Text() for column in chunk.columns},
            )

            total_rows += len(chunk)
            first_chunk = False

        # Prevent an empty source file from replacing a valid table.
        if first_chunk:
            raise ValueError(f"Source CSV is empty: {filename}")

        # Validate the temporary table before publishing it.
        validate_row_count(engine, temp_table, total_rows)

        # Replace the existing table in one transaction.
        with engine.begin() as connection:
            connection.execute(
                text(
                    f'DROP TABLE IF EXISTS '
                    f'"{SCHEMA_NAME}"."{table_name}"'
                )
            )
            connection.execute(
                text(
                    f'ALTER TABLE "{SCHEMA_NAME}"."{temp_table}" '
                    f'RENAME TO "{table_name}"'
                )
            )

        print(
            f"Loaded {total_rows:,} rows into "
            f"{SCHEMA_NAME}.{table_name}."
        )

    except Exception:
        # Remove the temporary table if ingestion fails.
        try:
            with engine.begin() as connection:
                connection.execute(
                    text(
                        f'DROP TABLE IF EXISTS '
                        f'"{SCHEMA_NAME}"."{temp_table}"'
                    )
                )
        except SQLAlchemyError as cleanup_error:
            print(f"Warning: temporary table cleanup failed: {cleanup_error}")

        raise


def main():
    """Run the complete CSV ingestion pipeline."""

    # Validate all source files before making database changes.
    validate_source_files()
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
