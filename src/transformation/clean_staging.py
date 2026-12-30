import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text

PROJECT_ROOT = Path(__file__).resolve().parents[2]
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
    load_dotenv(PROJECT_ROOT / ".env")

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
    
    
def create_clean_orders(engine):
    """Create the clean orders table."""
    query = text(
        """
        CREATE TABLE IF NOT EXISTS clean.orders (
            order_id VARCHAR(50) PRIMARY KEY,
            customer_id VARCHAR(50) NOT NULL,
            order_status VARCHAR(30) NOT NULL,
            order_purchase_timestamp TIMESTAMP NOT NULL,
            order_approved_at TIMESTAMP,
            order_delivered_carrier_date TIMESTAMP,
            order_delivered_customer_date TIMESTAMP,
            order_estimated_delivery_date TIMESTAMP NOT NULL,
            CONSTRAINT fk_orders_customers
                FOREIGN KEY (customer_id)
                REFERENCES clean.customers(customer_id)
        )
        """
    )

    with engine.begin() as connection:
        connection.execute(query)

    print("Created clean.orders table.")
   
    
def create_clean_order_items(engine):
    """Create the clean order_items table."""
    query = text(
        """
        CREATE TABLE IF NOT EXISTS clean.order_items (
            order_id VARCHAR(50) NOT NULL,
            order_item_id INTEGER NOT NULL,
            product_id VARCHAR(50) NOT NULL,
            seller_id VARCHAR(50) NOT NULL,
            shipping_limit_date TIMESTAMP NOT NULL,
            price NUMERIC(10, 2) NOT NULL,
            freight_value NUMERIC(10, 2) NOT NULL,

            CONSTRAINT pk_order_items
                PRIMARY KEY (order_id, order_item_id),

            CONSTRAINT fk_order_items_orders
                FOREIGN KEY (order_id)
                REFERENCES clean.orders(order_id),

            CONSTRAINT fk_order_items_products
                FOREIGN KEY (product_id)
                REFERENCES clean.products(product_id),

            CONSTRAINT fk_order_items_sellers
                FOREIGN KEY (seller_id)
                REFERENCES clean.sellers(seller_id),

            CONSTRAINT chk_order_items_price
                CHECK (price >= 0),

            CONSTRAINT chk_order_items_freight
                CHECK (freight_value >= 0)
        )
        """
    )

    with engine.begin() as connection:
        connection.execute(query)

    print("Created clean.order_items table.")
    
    
def create_clean_order_payments(engine):
    """Create the clean order payments table."""

    query = text(
        """
        CREATE TABLE IF NOT EXISTS clean.order_payments (
            order_id VARCHAR(50) NOT NULL,
            payment_sequential INTEGER NOT NULL,
            payment_type VARCHAR(30) NOT NULL,
            payment_installments INTEGER NOT NULL,
            payment_value NUMERIC(10, 2) NOT NULL,

            CONSTRAINT pk_order_payments
                PRIMARY KEY (order_id, payment_sequential),

            CONSTRAINT fk_order_payments_orders
                FOREIGN KEY (order_id)
                REFERENCES clean.orders(order_id),

            CONSTRAINT chk_order_payments_value
                CHECK (payment_value >= 0)
        )
        """
    )

    with engine.begin() as connection:
        connection.execute(query)

    print("Created clean.order_payments table.")
    
    
def create_clean_order_reviews(engine):
    """Create the clean order reviews table."""

    query = text(
        """
        CREATE TABLE IF NOT EXISTS clean.order_reviews (
            review_id VARCHAR(50) NOT NULL,
            order_id VARCHAR(50) NOT NULL,
            review_score INTEGER NOT NULL,
            review_comment_title TEXT,
            review_comment_message TEXT,
            review_creation_date TIMESTAMP NOT NULL,
            review_answer_timestamp TIMESTAMP NOT NULL,

            CONSTRAINT pk_order_reviews
                PRIMARY KEY (review_id, order_id),

            CONSTRAINT fk_order_reviews_orders
                FOREIGN KEY (order_id)
                REFERENCES clean.orders(order_id),

            CONSTRAINT chk_order_reviews_score
                CHECK (review_score BETWEEN 1 AND 5)
        )
        """
    )

    with engine.begin() as connection:
        connection.execute(query)

    print("Created clean.order_reviews table.")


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
            TRIM(s.geolocation_zip_code_prefix),
            TRIM(s.geolocation_lat)::NUMERIC,
            TRIM(s.geolocation_lng)::NUMERIC,
            TRIM(s.geolocation_city),
            TRIM(s.geolocation_state)
        FROM staging.geolocation s
        WHERE NULLIF(TRIM(s.geolocation_zip_code_prefix), '') IS NOT NULL
          AND NULLIF(TRIM(s.geolocation_lat), '') IS NOT NULL
          AND NULLIF(TRIM(s.geolocation_lng), '') IS NOT NULL
          AND NULLIF(TRIM(s.geolocation_city), '') IS NOT NULL
          AND NULLIF(TRIM(s.geolocation_state), '') IS NOT NULL
          AND NOT EXISTS (
              SELECT 1
              FROM clean.geolocation c
              WHERE c.geolocation_zip_code_prefix =
                    TRIM(s.geolocation_zip_code_prefix)
                AND c.geolocation_lat =
                    TRIM(s.geolocation_lat)::NUMERIC
                AND c.geolocation_lng =
                    TRIM(s.geolocation_lng)::NUMERIC
                AND c.geolocation_city =
                    TRIM(s.geolocation_city)
                AND c.geolocation_state =
                    TRIM(s.geolocation_state)
          )
        """
    )

    with engine.begin() as connection:
        result = connection.execute(query)

    print(
        f"Loaded {result.rowcount} geolocation records "
        "into clean.geolocation."
    )
    
    
def load_clean_orders(engine):
    """Load orders into the clean schema."""
    query = text(
        """
        INSERT INTO clean.orders (
            order_id,
            customer_id,
            order_status,
            order_purchase_timestamp,
            order_approved_at,
            order_delivered_carrier_date,
            order_delivered_customer_date,
            order_estimated_delivery_date
        )
        SELECT
            TRIM(order_id),
            TRIM(customer_id),
            TRIM(order_status),
            NULLIF(TRIM(order_purchase_timestamp), '')::TIMESTAMP,
            NULLIF(TRIM(order_approved_at), '')::TIMESTAMP,
            NULLIF(TRIM(order_delivered_carrier_date), '')::TIMESTAMP,
            NULLIF(TRIM(order_delivered_customer_date), '')::TIMESTAMP,
            NULLIF(TRIM(order_estimated_delivery_date), '')::TIMESTAMP
        FROM staging.orders
        ON CONFLICT (order_id) DO NOTHING
        """
    )

    with engine.begin() as connection:
        result = connection.execute(query)

    print(f"Loaded {result.rowcount} orders into clean.orders.")
    
    
def load_clean_order_items(engine):
    """Load order items into the clean schema."""
    query = text(
        """
        INSERT INTO clean.order_items (
            order_id,
            order_item_id,
            product_id,
            seller_id,
            shipping_limit_date,
            price,
            freight_value
        )
        SELECT
            TRIM(order_id),
            NULLIF(TRIM(order_item_id), '')::INTEGER,
            TRIM(product_id),
            TRIM(seller_id),
            NULLIF(TRIM(shipping_limit_date), '')::TIMESTAMP,
            NULLIF(TRIM(price), '')::NUMERIC(10, 2),
            NULLIF(TRIM(freight_value), '')::NUMERIC(10, 2)
        FROM staging.order_items
        ON CONFLICT (order_id, order_item_id) DO NOTHING
        """
    )

    with engine.begin() as connection:
        result = connection.execute(query)

    print(
        f"Loaded {result.rowcount} order items "
        "into clean.order_items."
    )    


def load_clean_order_payments(engine):
    """Load order payments into the clean schema."""

    query = text(
        """
        INSERT INTO clean.order_payments (
            order_id,
            payment_sequential,
            payment_type,
            payment_installments,
            payment_value
        )
        SELECT
            TRIM(order_id),
            NULLIF(TRIM(payment_sequential), '')::INTEGER,
            TRIM(payment_type),
            NULLIF(TRIM(payment_installments), '')::INTEGER,
            NULLIF(TRIM(payment_value), '')::NUMERIC(10, 2)
        FROM staging.order_payments
        ON CONFLICT (order_id, payment_sequential) DO NOTHING
        """
    )

    with engine.begin() as connection:
        result = connection.execute(query)

    print(
        f"Loaded {result.rowcount} payments "
        "into clean.order_payments."
    )
    
    
def load_clean_order_reviews(engine):
    """Load order reviews into the clean schema."""

    query = text(
        """
        INSERT INTO clean.order_reviews (
            review_id,
            order_id,
            review_score,
            review_comment_title,
            review_comment_message,
            review_creation_date,
            review_answer_timestamp
        )
        SELECT
            TRIM(review_id),
            TRIM(order_id),
            NULLIF(TRIM(review_score), '')::INTEGER,
            NULLIF(TRIM(review_comment_title), ''),
            NULLIF(TRIM(review_comment_message), ''),
            NULLIF(TRIM(review_creation_date), '')::TIMESTAMP,
            NULLIF(TRIM(review_answer_timestamp), '')::TIMESTAMP
        FROM staging.order_reviews
        ON CONFLICT (review_id, order_id) DO NOTHING
        """
    )

    with engine.begin() as connection:
        result = connection.execute(query)

    print(
        f"Loaded {result.rowcount} reviews "
        "into clean.order_reviews."
    )


def truncate_clean_tables(engine):
    """Clear all clean tables before a full refresh."""
    query = text(
        """
        TRUNCATE TABLE
            clean.order_items,
            clean.order_payments,
            clean.order_reviews,
            clean.orders,
            clean.customers,
            clean.products,
            clean.sellers,
            clean.category_translation,
            clean.geolocation
        """
    )

    with engine.begin() as connection:
        connection.execute(query)

    print("PASS: Clean tables truncated successfully.")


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
        create_clean_orders(engine)
        create_clean_order_items(engine)
        create_clean_order_payments(engine)
        create_clean_order_reviews(engine)
        truncate_clean_tables(engine)
        load_clean_customers(engine)
        load_clean_products(engine)
        load_clean_sellers(engine)
        load_clean_category_translation(engine)
        load_clean_geolocation(engine)
        load_clean_orders(engine)
        load_clean_order_items(engine)
        load_clean_order_payments(engine)
        load_clean_order_reviews(engine)
        print("\nStaging preparation checks completed successfully.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
    