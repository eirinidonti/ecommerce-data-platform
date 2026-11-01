import os

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

SOURCE_SCHEMA = "staging"
TARGET_SCHEMA = "clean"

SOURCE_TABLES = [
    "customers",
    "geolocation",
    "orders",
    "order_items",
    "order_payments",
    "order_reviews",
    "products",
    "sellers",
    "category_translation",
]

def create_db_engine():
    """Create a PostgreSQL connection using credentials from .env."""
    load_dotenv()

    connection_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME"),
    )

    return create_engine(connection_url)

def create_target_schema(engine):
    """Create the target schema if it does not exist."""
    with engine.begin() as connection:
        connection.execute(
            text(f'CREATE SCHEMA IF NOT EXISTS "{TARGET_SCHEMA}"')
        )
        
def check_source_schema(engine):
    """Check whether the source schema exists."""
    with engine.connect() as connection:
        result = connection.execute(
            text(
                """
                SELECT EXISTS (
                    SELECT 1
                    FROM information_schema.schemata
                    WHERE schema_name = :schema_name
                )
                """
            ),
            {"schema_name": SOURCE_SCHEMA},
        )

        schema_exists = result.scalar()

    if not schema_exists:
        raise ValueError(
            f"Source schema '{SOURCE_SCHEMA}' does not exist."
        )

    print(f"PASS: Source schema '{SOURCE_SCHEMA}' exists.")
    

def check_source_tables(engine, tables):
    """Check whether all expected source tables exist."""
    with engine.connect() as connection:
        result = connection.execute(
            text(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = :schema_name
                """
            ),
            {"schema_name": SOURCE_SCHEMA},
        )

        existing_tables = {row[0] for row in result}

    missing_tables = set(tables) - existing_tables

    if missing_tables:
        raise ValueError(
            f"Missing tables in schema '{SOURCE_SCHEMA}': "
            f"{sorted(missing_tables)}"
        )

    print(
        f"PASS: All {len(tables)} expected tables "
        f"exist in schema '{SOURCE_SCHEMA}'."
    )
    
def create_clean_customers(engine):
    """Create a typed customers table in the clean schema."""
    query = text(
        """
        CREATE TABLE IF NOT EXISTS clean.customers (
            customer_id VARCHAR(50) PRIMARY KEY,
            customer_unique_id VARCHAR(50) NOT NULL,
            customer_zip_code_prefix VARCHAR(10) NOT NULL,
            customer_city VARCHAR(100) NOT NULL,
            customer_state CHAR(2) NOT NULL
        )
        """
    )

    with engine.begin() as connection:
        connection.execute(query)

    print("PASS: Table 'clean.customers' is ready.")
    
def create_clean_products(engine):
    """Create a typed products table in the clean schema."""
    query = text(
        """
        CREATE TABLE IF NOT EXISTS clean.products (
            product_id VARCHAR(50) PRIMARY KEY,
            product_category_name VARCHAR(100),
            product_name_lenght INTEGER,
            product_description_lenght INTEGER,
            product_photos_qty INTEGER,
            product_weight_g NUMERIC,
            product_length_cm NUMERIC,
            product_height_cm NUMERIC,
            product_width_cm NUMERIC
        )
        """
    )

    with engine.begin() as connection:
        connection.execute(query)

    print("PASS: Table 'clean.products' is ready.")
    
def create_clean_sellers(engine):
    """Create a typed sellers table in the clean schema."""
    query = text(
        """
        CREATE TABLE IF NOT EXISTS clean.sellers (
            seller_id VARCHAR(50) PRIMARY KEY,
            seller_zip_code_prefix VARCHAR(10) NOT NULL,
            seller_city VARCHAR(100) NOT NULL,
            seller_state CHAR(2) NOT NULL
        )
        """
    )

    with engine.begin() as connection:
        connection.execute(query)

    print("PASS: Table 'clean.sellers' is ready.")
    

def create_clean_category_translation(engine):
    """Create a typed category translation table in the clean schema."""
    query = text(
        """
        CREATE TABLE IF NOT EXISTS clean.category_translation (
            product_category_name VARCHAR(100) PRIMARY KEY,
            product_category_name_english VARCHAR(100) NOT NULL
        )
        """
    )

    with engine.begin() as connection:
        connection.execute(query)

    print("PASS: Table 'clean.category_translation' is ready.")
    

def create_clean_geolocation(engine):
    """Create a typed geolocation table in the clean schema."""
    query = text(
        """
        CREATE TABLE IF NOT EXISTS clean.geolocation (
            geolocation_zip_code_prefix VARCHAR(10) NOT NULL,
            geolocation_lat NUMERIC(10, 8) NOT NULL,
            geolocation_lng NUMERIC(11, 8) NOT NULL,
            geolocation_city VARCHAR(100) NOT NULL,
            geolocation_state CHAR(2) NOT NULL
        )
        """
    )

    with engine.begin() as connection:
        connection.execute(query)

    print("PASS: Table 'clean.geolocation' is ready.")
    

def load_clean_products(engine):
    """Load products with cleaned values and appropriate data types."""
    query = text(
        """
        INSERT INTO clean.products (
            product_id,
            product_category_name,
            product_name_lenght,
            product_description_lenght,
            product_photos_qty,
            product_weight_g,
            product_length_cm,
            product_height_cm,
            product_width_cm
        )
        SELECT
            TRIM(product_id),
            NULLIF(TRIM(product_category_name), ''),
            NULLIF(TRIM(product_name_lenght), '')::INTEGER,
            NULLIF(TRIM(product_description_lenght), '')::INTEGER,
            NULLIF(TRIM(product_photos_qty), '')::INTEGER,
            NULLIF(TRIM(product_weight_g), '')::NUMERIC,
            NULLIF(TRIM(product_length_cm), '')::NUMERIC,
            NULLIF(TRIM(product_height_cm), '')::NUMERIC,
            NULLIF(TRIM(product_width_cm), '')::NUMERIC
        FROM staging.products
        WHERE NULLIF(TRIM(product_id), '') IS NOT NULL
        ON CONFLICT (product_id) DO NOTHING
        """
    )

    with engine.begin() as connection:
        result = connection.execute(query)

    print(
        f"Loaded {result.rowcount} product records "
        "into clean.products."
    )

def load_clean_customers(engine):
    """Load valid customer records into the clean schema."""
    query = text(
        """
        INSERT INTO clean.customers (
            customer_id,
            customer_unique_id,
            customer_zip_code_prefix,
            customer_city,
            customer_state
        )
        SELECT
            customer_id,
            customer_unique_id,
            customer_zip_code_prefix,
            customer_city,
            customer_state
        FROM staging.customers
        WHERE NULLIF(TRIM(customer_id), '') IS NOT NULL
          AND NULLIF(TRIM(customer_unique_id), '') IS NOT NULL
          AND NULLIF(TRIM(customer_zip_code_prefix), '') IS NOT NULL
          AND NULLIF(TRIM(customer_city), '') IS NOT NULL
          AND NULLIF(TRIM(customer_state), '') IS NOT NULL
        ON CONFLICT (customer_id) DO NOTHING
        """
    )

    with engine.begin() as connection:
        result = connection.execute(query)

    print(f"Loaded {result.rowcount} customer records into clean.customers.")
    
def load_clean_sellers(engine):
    """Load valid seller records into the clean schema."""
    query = text(
        """
        INSERT INTO clean.sellers (
            seller_id,
            seller_zip_code_prefix,
            seller_city,
            seller_state
        )
        SELECT
            TRIM(seller_id),
            TRIM(seller_zip_code_prefix),
            TRIM(seller_city),
            TRIM(seller_state)
        FROM staging.sellers
        WHERE NULLIF(TRIM(seller_id), '') IS NOT NULL
          AND NULLIF(TRIM(seller_zip_code_prefix), '') IS NOT NULL
          AND NULLIF(TRIM(seller_city), '') IS NOT NULL
          AND NULLIF(TRIM(seller_state), '') IS NOT NULL
        ON CONFLICT (seller_id) DO NOTHING
        """
    )

    with engine.begin() as connection:
        result = connection.execute(query)

    print(f"Loaded {result.rowcount} seller records into clean.sellers.")
    

def load_clean_category_translation(engine):
    """Load category translations into the clean schema."""
    query = text(
        """
        INSERT INTO clean.category_translation (
            product_category_name,
            product_category_name_english
        )
        SELECT
            TRIM(product_category_name),
            TRIM(product_category_name_english)
        FROM staging.category_translation
        WHERE NULLIF(TRIM(product_category_name), '') IS NOT NULL
          AND NULLIF(TRIM(product_category_name_english), '') IS NOT NULL
        ON CONFLICT (product_category_name) DO NOTHING
        """
    )

    with engine.begin() as connection:
        result = connection.execute(query)

    print(
        f"Loaded {result.rowcount} category translations "
        "into clean.category_translation."
    )
    
def load_clean_geolocation(engine):
    """Load geolocation records without exact duplicates."""
    query = text(
        """
        INSERT INTO clean.geolocation (
            geolocation_zip_code_prefix,
            geolocation_lat,
            geolocation_lng,
            geolocation_city,
            geolocation_state
        )
        SELECT DISTINCT
            TRIM(geolocation_zip_code_prefix),
            TRIM(geolocation_lat)::NUMERIC,
            TRIM(geolocation_lng)::NUMERIC,
            TRIM(geolocation_city),
            TRIM(geolocation_state)
        FROM staging.geolocation
        WHERE NULLIF(TRIM(geolocation_zip_code_prefix), '') IS NOT NULL
          AND NULLIF(TRIM(geolocation_lat), '') IS NOT NULL
          AND NULLIF(TRIM(geolocation_lng), '') IS NOT NULL
          AND NULLIF(TRIM(geolocation_city), '') IS NOT NULL
          AND NULLIF(TRIM(geolocation_state), '') IS NOT NULL
        """
    )

    with engine.begin() as connection:
        result = connection.execute(query)

    print(
        f"Loaded {result.rowcount} geolocation records "
        "into clean.geolocation."
    )
    
def main():
    """Run the staging transformation preparation checks."""
    engine = create_db_engine()

    try:
        check_source_schema(engine)
        check_source_tables(engine, SOURCE_TABLES)
        create_target_schema(engine)
        create_clean_customers(engine)
        create_clean_products(engine)
        create_clean_sellers(engine)
        create_clean_category_translation(engine)
        create_clean_geolocation(engine)
        load_clean_customers(engine)
        load_clean_products(engine)
        load_clean_sellers(engine)
        load_clean_category_translation(engine)
        load_clean_geolocation(engine)
        print("\nStaging preparation checks completed successfully.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
    