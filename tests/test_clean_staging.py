from unittest.mock import MagicMock, patch

import pytest

from transformation import clean_staging


def test_create_db_engine():
    with (
        patch.dict(
            "os.environ",
            {
                "DB_USER": "test_user",
                "DB_PASSWORD": "test_password",
                "DB_HOST": "localhost",
                "DB_PORT": "5432",
                "DB_NAME": "test_db",
            },
        ),
        patch.object(clean_staging, "load_dotenv") as mock_load_dotenv,
        patch.object(
            clean_staging,
            "create_engine",
            return_value=MagicMock(),
        ) as mock_create_engine,
    ):
        engine = clean_staging.create_db_engine()

    mock_load_dotenv.assert_called_once_with(
    clean_staging.PROJECT_ROOT / ".env"
    )
    mock_create_engine.assert_called_once()

    connection_url = mock_create_engine.call_args[0][0]

    assert connection_url.drivername == "postgresql+psycopg"
    assert connection_url.username == "test_user"
    assert connection_url.password == "test_password"
    assert connection_url.host == "localhost"
    assert connection_url.port == 5432
    assert connection_url.database == "test_db"

    assert engine is mock_create_engine.return_value
    
    
def test_create_target_schema():
    mock_engine = MagicMock()
    mock_connection = MagicMock()

    mock_engine.begin.return_value.__enter__.return_value = (
        mock_connection
    )

    clean_staging.create_target_schema(mock_engine)

    mock_engine.begin.assert_called_once()
    mock_connection.execute.assert_called_once()

    executed_query = str(
        mock_connection.execute.call_args[0][0]
    )

    assert 'CREATE SCHEMA IF NOT EXISTS "clean"' in executed_query
    
    
def test_check_source_schema_success(capsys):
    mock_engine = MagicMock()
    mock_connection = MagicMock()
    mock_result = MagicMock()

    mock_engine.connect.return_value.__enter__.return_value = (
        mock_connection
    )
    mock_connection.execute.return_value = mock_result
    mock_result.scalar.return_value = True

    clean_staging.check_source_schema(mock_engine)

    mock_connection.execute.assert_called_once()

    captured = capsys.readouterr()
    assert "PASS: Source schema 'staging' exists." in captured.out


def test_check_source_schema_missing():
    mock_engine = MagicMock()
    mock_connection = MagicMock()
    mock_result = MagicMock()

    mock_engine.connect.return_value.__enter__.return_value = (
        mock_connection
    )
    mock_connection.execute.return_value = mock_result
    mock_result.scalar.return_value = False

    with pytest.raises(
        ValueError,
        match="Source schema 'staging' does not exist.",
    ):
        clean_staging.check_source_schema(mock_engine)
        
        
def test_check_source_tables_success(capsys):
        mock_engine = MagicMock()
        mock_connection = MagicMock()

        mock_engine.connect.return_value.__enter__.return_value = (
            mock_connection
        )
        mock_connection.execute.return_value = [
            ("customers",),
            ("orders",),
            ("products",),
        ]

        clean_staging.check_source_tables(
            mock_engine,
            ["customers", "orders", "products"],
        )

        captured = capsys.readouterr()
        assert "PASS: All 3 expected tables exist" in captured.out


def test_check_source_tables_success(capsys):
    mock_engine = MagicMock()
    mock_connection = MagicMock()

    mock_engine.connect.return_value.__enter__.return_value = (
        mock_connection
    )
    mock_connection.execute.return_value = [
        ("customers",),
        ("orders",),
        ("products",),
    ]

    clean_staging.check_source_tables(
        mock_engine,
        ["customers", "orders", "products"],
    )

    captured = capsys.readouterr()
    assert "PASS: All 3 expected tables exist" in captured.out
    
    
def test_create_clean_customers():
    mock_engine = MagicMock()
    mock_connection = MagicMock()

    mock_engine.begin.return_value.__enter__.return_value = (
        mock_connection
    )

    clean_staging.create_clean_customers(mock_engine)

    mock_engine.begin.assert_called_once()
    mock_connection.execute.assert_called_once()

    executed_query = str(
        mock_connection.execute.call_args[0][0]
    )

    assert "CREATE TABLE IF NOT EXISTS clean.customers" in executed_query
    assert "customer_id VARCHAR(50) PRIMARY KEY" in executed_query
    assert "customer_unique_id VARCHAR(50) NOT NULL" in executed_query
    
@pytest.mark.parametrize(
    ("function_name", "table_name"),
    [
        ("create_clean_products", "products"),
        ("create_clean_sellers", "sellers"),
        ("create_clean_category_translation", "category_translation"),
        ("create_clean_geolocation", "geolocation"),
        ("create_clean_orders", "orders"),
        ("create_clean_order_items", "order_items"),
        ("create_clean_order_payments", "order_payments"),
        ("create_clean_order_reviews", "order_reviews"),
    ],
)


def test_create_clean_tables(function_name, table_name):
    mock_engine = MagicMock()
    mock_connection = MagicMock()

    mock_engine.begin.return_value.__enter__.return_value = (
        mock_connection
    )

    function = getattr(clean_staging, function_name)
    function(mock_engine)

    mock_engine.begin.assert_called_once()
    mock_connection.execute.assert_called_once()

    executed_query = str(
        mock_connection.execute.call_args[0][0]
    )

    assert f"CREATE TABLE IF NOT EXISTS clean.{table_name}" in executed_query
    
    
def test_load_clean_products(capsys):
    mock_engine = MagicMock()
    mock_connection = MagicMock()
    mock_result = MagicMock()

    mock_engine.begin.return_value.__enter__.return_value = (
        mock_connection
    )
    mock_connection.execute.return_value = mock_result
    mock_result.rowcount = 100

    clean_staging.load_clean_products(mock_engine)

    mock_connection.execute.assert_called_once()

    executed_query = str(
        mock_connection.execute.call_args[0][0]
    )

    assert "INSERT INTO clean.products" in executed_query
    assert "FROM staging.products" in executed_query
    assert "ON CONFLICT (product_id) DO NOTHING" in executed_query
    assert "NULLIF(TRIM(product_name_lenght), '')::INTEGER" in executed_query

    captured = capsys.readouterr()
    assert "Loaded 100 product records" in captured.out
    
@pytest.mark.parametrize(
    ("function_name", "table_name"),
    [
        ("load_clean_customers", "customers"),
        ("load_clean_sellers", "sellers"),
        ("load_clean_category_translation", "category_translation"),
        ("load_clean_geolocation", "geolocation"),
        ("load_clean_orders", "orders"),
        ("load_clean_order_items", "order_items"),
        ("load_clean_order_payments", "order_payments"),
        ("load_clean_order_reviews", "order_reviews"),
    ],
)


def test_load_clean_tables(function_name, table_name):
    mock_engine = MagicMock()
    mock_connection = MagicMock()
    mock_result = MagicMock()

    mock_engine.begin.return_value.__enter__.return_value = (
        mock_connection
    )
    mock_connection.execute.return_value = mock_result
    mock_result.rowcount = 50

    function = getattr(clean_staging, function_name)
    function(mock_engine)

    mock_connection.execute.assert_called_once()

    executed_query = str(
        mock_connection.execute.call_args[0][0]
    )

    assert f"INSERT INTO clean.{table_name}" in executed_query
    assert f"FROM staging.{table_name}" in executed_query
    if table_name == "geolocation":
        assert "SELECT DISTINCT" in executed_query
        assert "NOT EXISTS" in executed_query
    else:
        assert "ON CONFLICT" in executed_query
        
        
@patch("transformation.clean_staging.load_clean_order_reviews")
@patch("transformation.clean_staging.load_clean_order_payments")
@patch("transformation.clean_staging.load_clean_order_items")
@patch("transformation.clean_staging.load_clean_orders")
@patch("transformation.clean_staging.load_clean_geolocation")
@patch("transformation.clean_staging.load_clean_category_translation")
@patch("transformation.clean_staging.load_clean_sellers")
@patch("transformation.clean_staging.load_clean_customers")
@patch("transformation.clean_staging.load_clean_products")
@patch("transformation.clean_staging.create_clean_order_reviews")
@patch("transformation.clean_staging.create_clean_order_payments")
@patch("transformation.clean_staging.create_clean_order_items")
@patch("transformation.clean_staging.create_clean_orders")
@patch("transformation.clean_staging.create_clean_geolocation")
@patch("transformation.clean_staging.create_clean_category_translation")
@patch("transformation.clean_staging.create_clean_sellers")
@patch("transformation.clean_staging.create_clean_products")
@patch("transformation.clean_staging.create_clean_customers")
@patch("transformation.clean_staging.create_target_schema")
@patch("transformation.clean_staging.check_source_tables")
@patch("transformation.clean_staging.check_source_schema")
@patch("transformation.clean_staging.create_db_engine")
def test_main_success(
    mock_create_engine,
    mock_check_schema,
    mock_check_tables,
    mock_create_target,
    mock_create_customers,
    mock_create_products,
    mock_create_sellers,
    mock_create_category,
    mock_create_geolocation,
    mock_create_orders,
    mock_create_order_items,
    mock_create_order_payments,
    mock_create_order_reviews,
    mock_load_products,
    mock_load_customers,
    mock_load_sellers,
    mock_load_category,
    mock_load_geolocation,
    mock_load_orders,
    mock_load_order_items,
    mock_load_order_payments,
    mock_load_order_reviews,
    capsys,
):
    mock_engine = MagicMock()
    mock_create_engine.return_value = mock_engine

    clean_staging.main()

    mock_create_engine.assert_called_once()
    mock_check_schema.assert_called_once_with(mock_engine)
    mock_check_tables.assert_called_once_with(
        mock_engine,
        clean_staging.SOURCE_TABLES,
    )
    mock_create_target.assert_called_once_with(mock_engine)

    for mock_function in [
        mock_create_customers,
        mock_create_products,
        mock_create_sellers,
        mock_create_category,
        mock_create_geolocation,
        mock_create_orders,
        mock_create_order_items,
        mock_create_order_payments,
        mock_create_order_reviews,
        mock_load_products,
        mock_load_customers,
        mock_load_sellers,
        mock_load_category,
        mock_load_geolocation,
        mock_load_orders,
        mock_load_order_items,
        mock_load_order_payments,
        mock_load_order_reviews,
    ]:
        mock_function.assert_called_once_with(mock_engine)

    mock_engine.dispose.assert_called_once()

    captured = capsys.readouterr()
    assert "successfully" in captured.out.lower()
    
@patch("transformation.clean_staging.check_source_schema")
@patch("transformation.clean_staging.create_db_engine")


def test_main_failure(
    mock_create_engine,
    mock_check_schema,
):
    mock_engine = MagicMock()
    mock_create_engine.return_value = mock_engine

    mock_check_schema.side_effect = ValueError(
        "Source schema 'staging' does not exist."
    )

    with pytest.raises(
        ValueError,
        match="Source schema 'staging' does not exist.",
    ):
        clean_staging.main()

    mock_engine.dispose.assert_called_once()