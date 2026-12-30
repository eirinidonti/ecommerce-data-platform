from unittest.mock import MagicMock, call, patch

import pandas as pd
import pytest
from sqlalchemy.exc import SQLAlchemyError

from ingestion import validate_ingestion


def test_create_db_engine(monkeypatch):
    """Test database engine creation using environment variables."""
    monkeypatch.setenv("DB_USER", "test_user")
    monkeypatch.setenv("DB_PASSWORD", "test_password")
    monkeypatch.setenv("DB_HOST", "localhost")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_NAME", "test_db")

    engine = validate_ingestion.create_db_engine()

    try:
        assert engine.url.drivername == "postgresql+psycopg"
        assert engine.url.username == "test_user"
        assert engine.url.password == "test_password"
        assert engine.url.host == "localhost"
        assert engine.url.port == 5432
        assert engine.url.database == "test_db"
    finally:
        engine.dispose()
        
        
def test_validate_table_success(monkeypatch, tmp_path):
    """Test validation when CSV and database columns and null counts match."""
    csv_file = tmp_path / "customers.csv"
    csv_file.touch()

    monkeypatch.setattr(
        validate_ingestion,
        "RAW_DATA_DIR",
        tmp_path,
    )

    columns = ["customer_id", "customer_city"]
    chunk = pd.DataFrame(
        {
            "customer_id": ["1", "2"],
            "customer_city": ["Athens", "Paris"],
        }
    )

    inspector = MagicMock()
    inspector.get_columns.return_value = [
        {"name": column} for column in columns
    ]

    connection = MagicMock()
    connection.__enter__.return_value = connection

    with (
        patch.object(
            validate_ingestion.pd,
            "read_csv",
            side_effect=[
                pd.DataFrame(columns=columns),
                iter([chunk]),
            ],
        ),
        patch.object(
            validate_ingestion,
            "inspect",
            return_value=inspector,
        ),
        patch.object(
            validate_ingestion.pd,
            "read_sql_query",
            return_value=[chunk],
        ),
    ):
        engine = MagicMock()
        engine.connect.return_value = connection

        result = validate_ingestion.validate_table(
            engine,
            "customers.csv",
            "customers",
        )

    assert result is True
    
    
def test_validate_table_column_mismatch(monkeypatch, tmp_path):
    """Test validation when CSV and database columns do not match."""
    csv_file = tmp_path / "customers.csv"
    csv_file.touch()

    monkeypatch.setattr(
        validate_ingestion,
        "RAW_DATA_DIR",
        tmp_path,
    )

    inspector = MagicMock()
    inspector.get_columns.return_value = [
        {"name": "customer_id"},
        {"name": "customer_city"},
    ]

    with (
        patch.object(
            validate_ingestion.pd,
            "read_csv",
            return_value=pd.DataFrame(
                columns=["customer_id", "customer_state"]
            ),
        ),
        patch.object(
            validate_ingestion,
            "inspect",
            return_value=inspector,
        ),
    ):
        result = validate_ingestion.validate_table(
            MagicMock(),
            "customers.csv",
            "customers",
        )

    assert result is False
    
    
def test_validate_table_null_mismatch(monkeypatch, tmp_path):
    """Test validation when CSV and database null counts differ."""
    csv_file = tmp_path / "customers.csv"
    csv_file.touch()

    monkeypatch.setattr(
        validate_ingestion,
        "RAW_DATA_DIR",
        tmp_path,
    )

    columns = ["customer_id", "customer_city"]

    source_chunk = pd.DataFrame(
        {
            "customer_id": ["1", "2"],
            "customer_city": ["Athens", None],
        }
    )

    database_chunk = pd.DataFrame(
        {
            "customer_id": ["1", "2"],
            "customer_city": ["Athens", "Paris"],
        }
    )

    inspector = MagicMock()
    inspector.get_columns.return_value = [
        {"name": column} for column in columns
    ]

    connection = MagicMock()
    connection.__enter__.return_value = connection

    engine = MagicMock()
    engine.connect.return_value = connection

    with (
        patch.object(
            validate_ingestion.pd,
            "read_csv",
            side_effect=[
                pd.DataFrame(columns=columns),
                iter([source_chunk]),
            ],
        ),
        patch.object(
            validate_ingestion,
            "inspect",
            return_value=inspector,
        ),
        patch.object(
            validate_ingestion.pd,
            "read_sql_query",
            return_value=[database_chunk],
        ),
    ):
        result = validate_ingestion.validate_table(
            engine,
            "customers.csv",
            "customers",
        )

    assert result is False
    
    
def test_validate_table_database_error(monkeypatch, tmp_path):
    """Test validation when database query fails."""
    csv_file = tmp_path / "customers.csv"
    csv_file.touch()

    monkeypatch.setattr(
        validate_ingestion,
        "RAW_DATA_DIR",
        tmp_path,
    )

    columns = ["customer_id", "customer_city"]

    inspector = MagicMock()
    inspector.get_columns.return_value = [
        {"name": column} for column in columns
    ]

    engine = MagicMock()
    engine.connect.side_effect = SQLAlchemyError(
        "Database connection failed"
    )

    with (
        patch.object(
            validate_ingestion.pd,
            "read_csv",
            side_effect=[
                pd.DataFrame(columns=columns),
                iter([
                    pd.DataFrame(
                        {
                            "customer_id": ["1"],
                            "customer_city": ["Athens"],
                        }
                    )
                ]),
            ],
        ),
        patch.object(
            validate_ingestion,
            "inspect",
            return_value=inspector,
        ),pytest.raises(
        SQLAlchemyError,
        match="Database connection failed",
    )
    ):
        validate_ingestion.validate_table(
            engine,
            "customers.csv",
            "customers",
        )
            
            
def test_main_success(capsys):
    """Test main when all table validations succeed."""
    engine = MagicMock()

    with (
        patch.object(
            validate_ingestion,
            "create_db_engine",
            return_value=engine,
        ),
        patch.object(
            validate_ingestion,
            "validate_table",
            return_value=True,
        ) as mock_validate,
    ):
        validate_ingestion.main()

    assert mock_validate.call_count == len(validate_ingestion.CSV_FILES)

    expected_calls = [
        call(engine, filename, table_name)
        for filename, table_name in validate_ingestion.CSV_FILES.items()
    ]
    mock_validate.assert_has_calls(expected_calls)

    assert engine.dispose.call_count == 1

    captured = capsys.readouterr()
    assert "Validation passed: 9/9 tables." in captured.out
    
    
def test_main_validation_failure(capsys):
    """Test main when one or more table validations fail."""
    engine = MagicMock()

    with (
        patch.object(
            validate_ingestion,
            "create_db_engine",
            return_value=engine,
        ),
        patch.object(
            validate_ingestion,
            "validate_table",
            side_effect=[True] * 8 + [False],
        ),pytest.raises(
        SystemExit,
        match="Some ingestion validation checks failed.",
    )
    ):
        validate_ingestion.main()

    assert engine.dispose.call_count == 1

    captured = capsys.readouterr()
    assert "Validation passed: 8/9 tables." in captured.out
    
    
