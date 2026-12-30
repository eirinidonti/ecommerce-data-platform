from unittest.mock import MagicMock, patch

from quality import validate_staging


def test_create_db_engine():
    with patch.dict(
        "os.environ",
        {
            "DB_USER": "test_user",
            "DB_PASSWORD": "test_password",
            "DB_HOST": "localhost",
            "DB_PORT": "5432",
            "DB_NAME": "test_db",
        },
    ), patch.object(
        validate_staging,
        "create_engine",
    ) as mock_create_engine:
        engine = validate_staging.create_db_engine()

    mock_create_engine.assert_called_once()
    assert engine == mock_create_engine.return_value
    
    
def test_check_required_columns_success():
    mock_connection = MagicMock()
    mock_connection.execute.return_value.scalar_one.return_value = 0

    result = validate_staging.check_required_columns(
        mock_connection,
        "customers",
        ["customer_id", "customer_city"],
    )

    assert result is True
    assert mock_connection.execute.call_count == 2
    
    
def test_check_required_columns_failure():
    mock_connection = MagicMock()
    mock_connection.execute.side_effect = [
        MagicMock(scalar_one=MagicMock(return_value=0)),
        MagicMock(scalar_one=MagicMock(return_value=5)),
    ]

    result = validate_staging.check_required_columns(
        mock_connection,
        "customers",
        ["customer_id", "customer_city"],
    )

    assert result is False
    assert mock_connection.execute.call_count == 2
    
    
def test_check_unique_key_success():
    mock_connection = MagicMock()
    mock_connection.execute.return_value.scalar_one.return_value = 0

    result = validate_staging.check_unique_key(
        mock_connection,
        "customers",
        "customer_id",
    )

    assert result is True
    
    
def test_check_unique_key_failure():
    mock_connection = MagicMock()
    mock_connection.execute.side_effect = [
        MagicMock(scalar_one=MagicMock(return_value=0)),
        MagicMock(scalar_one=MagicMock(return_value=3)),
    ]

    result = validate_staging.check_unique_key(
        mock_connection,
        "customers",
        "customer_id",
    )

    assert result is False
    assert mock_connection.execute.call_count == 2
    
    
def test_check_composite_key_success():
    mock_connection = MagicMock()
    mock_connection.execute.return_value.scalar_one.return_value = 0

    result = validate_staging.check_composite_key(
        mock_connection,
        "order_items",
        ["order_id", "order_item_id"],
    )

    assert result is True
    
    
def test_check_composite_key_failure():
    mock_connection = MagicMock()
    mock_connection.execute.return_value.scalar_one.return_value = 2

    result = validate_staging.check_composite_key(
        mock_connection,
        "order_items",
        ["order_id", "order_item_id"],
    )

    assert result is False
    
    
def test_check_relationship_success():
    mock_connection = MagicMock()
    mock_connection.execute.return_value.scalar_one.return_value = 0

    result = validate_staging.check_relationship(
        mock_connection,
        "orders",
        "customer_id",
        "customers",
        "customer_id",
    )

    assert result is True
    
    
def test_check_relationship_failure():
    mock_connection = MagicMock()
    mock_connection.execute.return_value.scalar_one.return_value = 5

    result = validate_staging.check_relationship(
        mock_connection,
        "orders",
        "customer_id",
        "customers",
        "customer_id",
    )

    assert result is False
    
    
def test_check_value_range_success():
    mock_connection = MagicMock()
    mock_connection.execute.return_value.scalar_one.return_value = 0

    result = validate_staging.check_value_range(
        mock_connection,
        "order_reviews",
        "review_score",
        1,
        5,
    )

    assert result is True
    
    
def test_check_value_range_failure():
    mock_connection = MagicMock()
    mock_connection.execute.return_value.scalar_one.return_value = 3

    result = validate_staging.check_value_range(
        mock_connection,
        "order_reviews",
        "review_score",
        1,
        5,
    )

    assert result is False
    
    
def test_main_success(capsys):
    mock_engine = MagicMock()

    with (
        patch.object(
            validate_staging,
            "create_db_engine",
            return_value=mock_engine,
        ),
        patch.object(
            validate_staging,
            "check_required_columns",
            return_value=True,
        ),
        patch.object(
            validate_staging,
            "check_unique_key",
            return_value=True,
        ),
        patch.object(
            validate_staging,
            "check_composite_key",
            return_value=True,
        ),
        patch.object(
            validate_staging,
            "check_relationship",
            return_value=True,
        ),
        patch.object(
            validate_staging,
            "check_value_range",
            return_value=True,
        ),
    ):
        validate_staging.main()

    mock_engine.dispose.assert_called_once()

    captured = capsys.readouterr()
    assert "Passed: 22" in captured.out
    assert "Failed: 0" in captured.out
    assert "Overall status: PASS" in captured.out
    
    
def test_main_validation_failure(capsys):
    mock_engine = MagicMock()

    with (
        patch.object(
            validate_staging,
            "create_db_engine",
            return_value=mock_engine,
        ),
        patch.object(
            validate_staging,
            "check_required_columns",
            side_effect=[True, False, True, True, True, True, True],
        ),
        patch.object(
            validate_staging,
            "check_unique_key",
            return_value=True,
        ),
        patch.object(
            validate_staging,
            "check_composite_key",
            return_value=True,
        ),
        patch.object(
            validate_staging,
            "check_relationship",
            return_value=True,
        ),
        patch.object(
            validate_staging,
            "check_value_range",
            return_value=True,
        ),
    ):
        validate_staging.main()

    mock_engine.dispose.assert_called_once()

    captured = capsys.readouterr()
    assert "Passed: 21" in captured.out
    assert "Failed: 1" in captured.out
    assert "Overall status: FAIL" in captured.out
    
    