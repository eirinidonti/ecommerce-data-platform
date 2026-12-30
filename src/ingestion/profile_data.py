from pathlib import Path

import pandas as pd

# Find data/raw and find all CSV files in it 
# and for every CSV file, print the number of rows, columns, column names, data types, and missing values.

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"


def profile_dataset(file_path: Path) -> None:
    df = pd.read_csv(file_path, low_memory=False)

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
    missing_count = df[column].isna().sum()
    duplicate_count = df[column].duplicated().sum()

    print(
        f"{column}: "
        f"{unique_count:,} unique values "
        f"/ {len(df):,} rows "
        f"| {missing_count:,} missing "
        f"| {duplicate_count:,} duplicate values"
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
    
    # Determine how many reviews are associated with each order.
    # This helps identify whether an order can have multiple review records.
    
    print(f"\n{'=' * 60}")
    print("RELATIONSHIP CARDINALITY")
    print(f"{'=' * 60}")

    reviews = pd.read_csv(
        RAW_DATA_DIR / "olist_order_reviews_dataset.csv"
    )

    reviews_per_order = reviews.groupby("order_id").size()

    print("\nReviews per order:")
    print(f"Orders with 1 review: {(reviews_per_order == 1).sum():,}")
    print(f"Orders with 2 reviews: {(reviews_per_order == 2).sum():,}")
    print(f"Orders with 3+ reviews: {(reviews_per_order >= 3).sum():,}")

    # Determine how many orders are associated with each real customer.
    # customer_unique_id represents the same customer across different customer_id records.
    orders_per_customer = (
        orders.merge(
            customers[["customer_id", "customer_unique_id"]],
            on="customer_id",
            how="left",
        )
        .groupby("customer_unique_id")["order_id"]
        .nunique()
    )

    print("\nOrders per customer:")
    print(
        f"Customers with 1 customer_id: "
        f"{(orders_per_customer == 1).sum():,}"
    )
    print(
        f"Customers with 2 customer_ids: "
        f"{(orders_per_customer == 2).sum():,}"
    )
    print(
        f"Customers with 3+ customer_ids: "
        f"{(orders_per_customer >= 3).sum():,}"
    )

    # Check whether all product categories have a corresponding English translation.
    # This ensures the product dimension can provide a consistent English category name.
    translations = pd.read_csv(
        RAW_DATA_DIR / "product_category_name_translation.csv"
    )

    product_categories = set(
        products["product_category_name"].dropna()
    )

    translated_categories = set(
        translations["product_category_name"].dropna()
    )

    missing_translations = product_categories - translated_categories

    print("\nProduct category translations:")
    print(
        f"Product categories: "
        f"{len(product_categories):,}"
    )
    print(
        f"Translated categories: "
        f"{len(translated_categories):,}"
    )
    print(
        f"Categories without translation: "
        f"{len(missing_translations):,}"
    )
    
    # Display the product categories that do not have an English translation.
    # This helps determine how these categories should be handled during transformation.
    if missing_translations:
        print("Categories without translation:")
        for category in sorted(missing_translations):
            print(f"- {category}")

if __name__ == "__main__":
    main()