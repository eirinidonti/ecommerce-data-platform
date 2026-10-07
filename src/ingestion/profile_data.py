from pathlib import Path
import pandas as pd

# Find data/raw and find all CSV files in it 
# and for every CSV file, print the number of rows, columns, column names, data types, and missing values.

RAW_DATA_DIR = Path("data/raw")


def profile_dataset(file_path: Path) -> None:
    df = pd.read_csv(file_path)

    print(f"\n{'=' * 60}")
    print(f"Dataset: {file_path.name}")
    print(f"{'=' * 60}")

    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns)}")

    print("\nColumns and data types:")
    print(df.dtypes)

    print("\nMissing values:")
    print(df.isnull().sum())

    print(f"\nDuplicate rows: {df.duplicated().sum():,}")


def check_unique_key(df: pd.DataFrame, column: str) -> None:
    unique_count = df[column].nunique()

    print(
        f"{column}: "
        f"{unique_count:,} unique values "
        f"/ {len(df):,} rows"
    )


def check_relationship(
    child_df: pd.DataFrame,
    child_column: str,
    parent_df: pd.DataFrame,
    parent_column: str,
) -> None:
    child_values = set(child_df[child_column].dropna())
    parent_values = set(parent_df[parent_column].dropna())

    missing_values = child_values - parent_values

    print(
        f"{child_column} -> {parent_column}: "
        f"{len(missing_values):,} unmatched values"
    )


def main() -> None:
    csv_files = sorted(RAW_DATA_DIR.glob("*.csv"))

    if not csv_files:
        print("No CSV files found in data/raw/")
        return

    for file_path in csv_files:
        profile_dataset(file_path)

    print(f"\n{'=' * 60}")
    print("KEY PROFILING")
    print(f"{'=' * 60}")

    customers = pd.read_csv(
        RAW_DATA_DIR / "olist_customers_dataset.csv"
    )
    orders = pd.read_csv(
        RAW_DATA_DIR / "olist_orders_dataset.csv"
    )
    products = pd.read_csv(
        RAW_DATA_DIR / "olist_products_dataset.csv"
    )
    sellers = pd.read_csv(
        RAW_DATA_DIR / "olist_sellers_dataset.csv"
    )
    order_items = pd.read_csv(
        RAW_DATA_DIR / "olist_order_items_dataset.csv"
    )

    print("\nUnique keys:")

    check_unique_key(customers, "customer_id")
    check_unique_key(customers, "customer_unique_id")
    check_unique_key(orders, "order_id")
    check_unique_key(products, "product_id")
    check_unique_key(sellers, "seller_id")

    print(f"\n{'=' * 60}")
    print("RELATIONSHIP CHECKS")
    print(f"{'=' * 60}")

    check_relationship(
        orders,
        "customer_id",
        customers,
        "customer_id",
    )

    check_relationship(
        order_items,
        "product_id",
        products,
        "product_id",
    )

    check_relationship(
        order_items,
        "seller_id",
        sellers,
        "seller_id",
    )

    check_relationship(
        order_items,
        "order_id",
        orders,
        "order_id",
    )
    
    # Analyze the cardinality of orders to understand
    # one-to-many relationships with items and payments.

    print(f"\n{'=' * 60}")
    print("ORDER CARDINALITY")
    print(f"{'=' * 60}")

    # Determine how many items are associated with each order.
    # This helps identify the grain of the order-item relationship.
    
    items_per_order = order_items.groupby("order_id").size()

    print("\nItems per order:")
    print(f"Orders with 1 item: {(items_per_order == 1).sum():,}")
    print(f"Orders with 2 items: {(items_per_order == 2).sum():,}")
    print(f"Orders with 3+ items: {(items_per_order >= 3).sum():,}")

    # Determine how many payment records are associated with each order.
    # Multiple payment records must be considered when designing
    # the warehouse to avoid double-counting during joins.
    payments = pd.read_csv(
        RAW_DATA_DIR / "olist_order_payments_dataset.csv"
    )

    payments_per_order = payments.groupby("order_id").size()

    print("\nPayments per order:")
    print(f"Orders with 1 payment: {(payments_per_order == 1).sum():,}")
    print(f"Orders with 2 payments: {(payments_per_order == 2).sum():,}")
    print(f"Orders with 3+ payments: {(payments_per_order >= 3).sum():,}")

if __name__ == "__main__":
    main()