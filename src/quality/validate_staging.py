
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

# Load database settings from the project's .env file.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")

SCHEMA_NAME = "staging"


def create_db_engine():
    """Create a SQLAlchemy engine using the project's database settings."""
    connection_url = URL.create(
        drivername="postgresql+psycopg",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME"),
    )
    return create_engine(connection_url)


def check_required_columns(connection, table_name, columns):
    """Report empty values in columns that should always be populated."""
    print(f"\nChecking required columns in {SCHEMA_NAME}.{table_name}:")
    all_passed = True
    for column in columns:
        query = text(
            f'''
            SELECT COUNT(*)
            FROM "{SCHEMA_NAME}"."{table_name}"
            WHERE "{column}" IS NULL
               OR BTRIM("{column}") = ''
            '''
        )

        count = connection.execute(query).scalar_one()

        if count == 0:
            print(f"PASS: {column} has no empty values.")
        else:
            print(f"FAIL: {column} has {count:,} empty values.")
            all_passed = False

    return all_passed


def check_unique_key(connection, table_name, column):
    """Check that a column contains no duplicate or empty keys."""
    query = text(
        f'''
        SELECT COUNT(*)
        FROM "{SCHEMA_NAME}"."{table_name}"
        WHERE "{column}" IS NULL
           OR BTRIM("{column}") = ''
        '''
    )

    empty_count = connection.execute(query).scalar_one()

    duplicate_query = text(
        f'''
        SELECT COUNT(*)
        FROM (
            SELECT "{column}"
            FROM "{SCHEMA_NAME}"."{table_name}"
            GROUP BY "{column}"
            HAVING COUNT(*) > 1
        ) AS duplicate_keys
        '''
    )

    duplicate_count = connection.execute(
        duplicate_query
    ).scalar_one()

    passed = empty_count == 0 and duplicate_count == 0

    if passed:
        print(
            f"PASS: {table_name}.{column} contains "
            "unique, non-empty values."
        )
    else:
        print(
            f"FAIL: {table_name}.{column} has "
            f"{empty_count:,} empty and "
            f"{duplicate_count:,} duplicated keys."
        )

    return passed


def check_composite_key(connection, table_name, columns):
    """Check that a combination of columns uniquely identifies each row."""
    column_list = ", ".join(f'"{column}"' for column in columns)

    query = text(
        f'''
        SELECT COUNT(*)
        FROM (
            SELECT {column_list}
            FROM "{SCHEMA_NAME}"."{table_name}"
            GROUP BY {column_list}
            HAVING COUNT(*) > 1
        ) AS duplicate_keys
        '''
    )

    duplicate_count = connection.execute(query).scalar_one()
    key_name = ", ".join(columns)

    if duplicate_count == 0:
        print(
            f"PASS: {table_name}({key_name}) "
            f"contains unique combinations."
        )
    else:
        print(
            f"FAIL: {table_name}({key_name}) has "
            f"{duplicate_count:,} duplicated combinations."
        )

    return duplicate_count == 0


def check_relationship(
    connection,
    child_table,
    child_column,
    parent_table,
    parent_column,
):
    """Check that non-empty child keys exist in the parent table."""
    query = text(
        f'''
        SELECT COUNT(*)
        FROM "{SCHEMA_NAME}"."{child_table}" AS child
        WHERE child."{child_column}" IS NOT NULL
          AND BTRIM(child."{child_column}") <> ''
          AND NOT EXISTS (
              SELECT 1
              FROM "{SCHEMA_NAME}"."{parent_table}" AS parent
              WHERE parent."{parent_column}" = child."{child_column}"
          )
        '''
    )

    unmatched_count = connection.execute(query).scalar_one()

    relationship = (
        f"{child_table}.{child_column} -> "
        f"{parent_table}.{parent_column}"
    )

    if unmatched_count == 0:
        print(f"PASS: {relationship} has no unmatched keys.")
    else:
        print(
            f"FAIL: {relationship} has "
            f"{unmatched_count:,} unmatched rows."
        )
        
    return unmatched_count == 0
    
    
def check_value_range(
    connection,
    table_name,
    column,
    minimum,
    maximum,
):
    """Check that non-empty values are numeric and within an allowed range."""
    query = text(
        f'''
        SELECT COUNT(*)
        FROM "{SCHEMA_NAME}"."{table_name}"
        WHERE COALESCE(BTRIM("{column}"), '') <> ''
          AND CASE
              WHEN BTRIM("{column}") ~ '^[+-]?[0-9]+(\\.[0-9]+)?$'
              THEN BTRIM("{column}")::NUMERIC < :minimum
                OR BTRIM("{column}")::NUMERIC > :maximum
              ELSE TRUE
          END
        '''
    )

    invalid_count = connection.execute(
        query,
        {"minimum": minimum, "maximum": maximum},
    ).scalar_one()

    if invalid_count == 0:
        print(
            f"PASS: {table_name}.{column} contains "
            f"values in the range {minimum}-{maximum}."
        )
    else:
        print(
            f"FAIL: {table_name}.{column} has "
            f"{invalid_count:,} invalid values."
        )

    return invalid_count == 0


def main():
    results = []
    engine = create_db_engine()

    try:
        with engine.connect() as connection:
            results.append(
            check_required_columns(
                connection,
                "customers",
                [
                    "customer_id",
                    "customer_unique_id",
                    "customer_zip_code_prefix",
                    "customer_city",
                    "customer_state",
                ],
            )
            )
            
            results.append(
                check_unique_key(connection, "customers", "customer_id")
            )
            results.append(
                check_unique_key(connection, "orders", "order_id")
            )
            results.append(
                check_unique_key(connection, "products", "product_id")
            )
            results.append(
                check_unique_key(connection, "sellers", "seller_id")
            )
            
            results.append(
                check_required_columns(
                    connection,
                    "sellers",
                    ["seller_id"],
                )
            )
            
            results.append(
                check_required_columns(
                    connection,
                    "products",
                    ["product_id"],
                )
            )
            
            results.append(
                check_required_columns(
                    connection,
                    "orders",
                    ["order_id", "customer_id"],
                )
            )
            
            results.append(
                check_composite_key(
                    connection,
                    "order_items",
                    ["order_id", "order_item_id"],
                )
            )
            
            results.append(
                check_required_columns(
                    connection,
                    "order_items",
                    ["order_id", "order_item_id", "product_id", "seller_id"],
                )
            )
            
            results.append(
                check_required_columns(
                    connection,
                    "order_payments",
                    ["order_id", "payment_sequential"],
                )
            )

            results.append(
                check_required_columns(
                    connection,
                    "order_reviews",
                    ["review_id", "order_id"],
                )
            )
            
            results.append(
                check_relationship(
                    connection,
                    "orders",
                    "customer_id",
                    "customers",
                    "customer_id",
                )
            )

            results.append(
                check_relationship(
                    connection,
                    "order_items",
                    "order_id",
                    "orders",
                    "order_id",
                )
            )

            results.append(
                check_relationship(
                    connection,
                    "order_items",
                    "product_id",
                    "products",
                    "product_id",
                )
            )

            results.append(
                check_relationship(
                    connection,
                    "order_items",
                    "seller_id",
                    "sellers",
                    "seller_id",
                )
            )
            
            results.append(
                check_relationship(
                    connection,
                    "order_payments",
                    "order_id",
                    "orders",
                    "order_id",
                )
            )
            
            results.append(
                check_value_range(
                    connection,
                    "order_reviews",
                    "review_score",
                    1,
                    5,
                )
            )
            
            results.append(
                check_value_range(
                    connection,
                    "order_payments",
                    "payment_value",
                    0,
                    999999999,
                )
            )
            
            results.append(
                check_value_range(
                    connection,
                    "order_payments",
                    "payment_installments",
                    0,
                    99,
                )
            )
            
            
            results.append(
                check_value_range(
                    connection,
                    "order_items",
                    "price",
                    0,
                999999999,
              )
            )
            
            results.append(
                check_value_range(
                    connection,
                    "order_items",
                "freight_value",
                0,
                999999999,
            )
            )
            
    finally:
        engine.dispose()

    passed = sum(results)
    failed = len(results) - passed

    print("\nValidation summary")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Overall status: {'PASS' if failed == 0 else 'FAIL'}")


if __name__ == "__main__":
    main()
