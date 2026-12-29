from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from ingestion import validate_data_integrity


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
        validate_data_integrity,
        "create_engine",
    ) as mock_create_engine:
        engine = validate_data_integrity.create_db_engine()

    mock_create_engine.assert_called_once()
    assert engine == mock_create_engine.return_value
    
@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("Athens", "Athens"),
        ("123", "123"),
        ("", ""),
        (None, None),
        (float("nan"), None),
    ],
)
def test_normalize_value(value, expected):
    result = validate_data_integrity.normalize_value(value)

    assert result == expected
    
def test_row_hash():
    row = ("customer_1", "Athens", "GR")

    result = validate_data_integrity.row_hash(row)

    assert isinstance(result, str)
    assert len(result) == 64
    assert result == validate_data_integrity.row_hash(row)
    
def test_row_hash_different_rows():
    row_1 = ("customer_1", "Athens", "GR")
    row_2 = ("customer_2", "Athens", "GR")

    assert (
        validate_data_integrity.row_hash(row_1)
        != validate_data_integrity.row_hash(row_2)
    )
    
def test_count_csv_hashes():
    chunk = pd.DataFrame(
        [
            ["customer_1", "Athens"],
            ["customer_2", "Thessaloniki"],
            ["customer_1", "Athens"],
        ],
        columns=["customer_id", "city"],
    )

    with patch.object(
        validate_data_integrity.pd,
        "read_csv",
        return_value=iter([chunk]),
    ):
        result = validate_data_integrity.count_csv_hashes("test.csv")

    expected_hash = validate_data_integrity.row_hash(
        ("customer_1", "Athens")
    )

    assert result[expected_hash] == 2
    assert len(result) == 2
    assert sum(result.values()) == 3
    
def test_count_database_hashes():
    rows = [
        ("customer_1", "Athens"),
        ("customer_2", "Thessaloniki"),
        ("customer_1", "Athens"),
    ]

    mock_result = MagicMock()
    mock_result.fetchmany.side_effect = [
        rows,
        [],
    ]

    mock_connection = MagicMock()
    mock_connection.execution_options.return_value.execute.return_value = (
        mock_result
    )

    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = (
        mock_connection
    )

    result = validate_data_integrity.count_database_hashes(
        mock_engine,
        "customers",
        ["customer_id", "city"],
    )

    expected_hash = validate_data_integrity.row_hash(
        ("customer_1", "Athens")
    )

    assert result[expected_hash] == 2
    assert len(result) == 2
    assert sum(result.values()) == 3
    assert mock_result.fetchmany.call_count == 2
    
def test_validate_table_success():
    columns = ["customer_id", "city"]
    hashes = {
        "hash_1": 2,
        "hash_2": 1,
    }

    mock_connection = MagicMock()
    mock_connection.execute.return_value = [
        ("customer_id",),
        ("city",),
    ]

    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = (
        mock_connection
    )

    with (
        patch.object(
            validate_data_integrity.pd,
            "read_csv",
            return_value=pd.DataFrame(columns=columns),
        ),
        patch.object(
            validate_data_integrity,
            "count_csv_hashes",
            return_value=hashes,
        ),
        patch.object(
            validate_data_integrity,
            "count_database_hashes",
            return_value=hashes.copy(),
        ),
    ):
        result = validate_data_integrity.validate_table(
            mock_engine,
            "olist_customers_dataset.csv",
            "customers",
        )

    assert result is True
    
def test_validate_table_column_mismatch():
    mock_connection = MagicMock()
    mock_connection.execute.return_value = [
        ("customer_id",),
        ("city",),
    ]

    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = (
        mock_connection
    )

    with (
        patch.object(
            validate_data_integrity.pd,
            "read_csv",
            return_value=pd.DataFrame(
                columns=["customer_id", "state"]
            ),
        ),
        patch.object(
            validate_data_integrity,
            "count_csv_hashes",
        ) as mock_csv_hashes,
        patch.object(
            validate_data_integrity,
            "count_database_hashes",
        ) as mock_db_hashes,
    ):
        result = validate_data_integrity.validate_table(
            mock_engine,
            "olist_customers_dataset.csv",
            "customers",
        )

    assert result is False
    mock_csv_hashes.assert_not_called()
    mock_db_hashes.assert_not_called()
    
def test_validate_table_row_mismatch():
    source_hashes = {"hash_1": 2, "hash_2": 1}
    database_hashes = {"hash_1": 2, "hash_3": 1}

    mock_connection = MagicMock()
    mock_connection.execute.return_value = [
        ("customer_id",),
        ("city",),
    ]

    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = (
        mock_connection
    )

    with (
        patch.object(
            validate_data_integrity.pd,
            "read_csv",
            return_value=pd.DataFrame(
                columns=["customer_id", "city"]
            ),
        ),
        patch.object(
            validate_data_integrity,
            "count_csv_hashes",
            return_value=source_hashes,
        ),
        patch.object(
            validate_data_integrity,
            "count_database_hashes",
            return_value=database_hashes,
        ),
    ):
        result = validate_data_integrity.validate_table(
            mock_engine,
            "olist_customers_dataset.csv",
            "customers",
        )

    assert result is False
    
def test_main_success(capsys):
    mock_engine = MagicMock()

    with (
        patch.object(
            validate_data_integrity,
            "create_db_engine",
            return_value=mock_engine,
        ),
        patch.object(
            validate_data_integrity,
            "inspect_customer_rows",
        ),
        patch.object(
            validate_data_integrity,
            "validate_table",
            return_value=True,
        ) as mock_validate,
    ):
        validate_data_integrity.main()

    assert mock_validate.call_count == 9
    mock_engine.dispose.assert_called_once()

    captured = capsys.readouterr()
    assert "Integrity validation: 9/9 passed." in captured.out
    
def test_main_validation_failure(capsys):
    mock_engine = MagicMock()

    validation_results = [True] * 8 + [False]

    with (
        patch.object(
            validate_data_integrity,
            "create_db_engine",
            return_value=mock_engine,
        ),
        patch.object(
            validate_data_integrity,
            "inspect_customer_rows",
        ),
        patch.object(
            validate_data_integrity,
            "validate_table",
            side_effect=validation_results,
        ),pytest.raises(SystemExit, match="Integrity validation failed.")
    ):
        validate_data_integrity.main()

    mock_engine.dispose.assert_called_once()

    captured = capsys.readouterr()
    assert "Integrity validation: 8/9 passed." in captured.out