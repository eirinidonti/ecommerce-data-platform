from unittest.mock import MagicMock, patch

import pytest

from ingestion import ingest_data


def test_validate_source_files_success(monkeypatch, tmp_path):
    """Validation succeeds when all required CSV files exist."""
    for filename in ingest_data.CSV_FILES:
        (tmp_path / filename).touch()

    monkeypatch.setattr(ingest_data, "RAW_DATA_DIR", tmp_path)

    ingest_data.validate_source_files()


def test_validate_source_files_missing_file(monkeypatch, tmp_path):
    """Validation fails when a required CSV file is missing."""
    for filename in ingest_data.CSV_FILES:
        (tmp_path / filename).touch()

    missing_file = next(iter(ingest_data.CSV_FILES))
    (tmp_path / missing_file).unlink()

    monkeypatch.setattr(ingest_data, "RAW_DATA_DIR", tmp_path)

    with pytest.raises(FileNotFoundError, match=missing_file):
        ingest_data.validate_source_files()


def test_validate_source_files_empty_directory(monkeypatch, tmp_path):
    """Validation fails when all required CSV files are missing."""
    monkeypatch.setattr(ingest_data, "RAW_DATA_DIR", tmp_path)

    with pytest.raises(FileNotFoundError):
        ingest_data.validate_source_files()
        
        
def test_create_db_engine(monkeypatch):
    """Create a PostgreSQL engine using environment variables."""
    monkeypatch.setenv("DB_USER", "test_user")
    monkeypatch.setenv("DB_PASSWORD", "test_password")
    monkeypatch.setenv("DB_HOST", "localhost")
    monkeypatch.setenv("DB_PORT", "5432")
    monkeypatch.setenv("DB_NAME", "test_db")

    engine = ingest_data.create_db_engine()

    try:
        url = engine.url

        assert url.drivername == "postgresql+psycopg"
        assert url.username == "test_user"
        assert url.password == "test_password"
        assert url.host == "localhost"
        assert url.port == 5432
        assert url.database == "test_db"
    finally:
        engine.dispose()
        
        
def test_create_staging_schema():
    """Create the staging schema if it does not exist."""
    engine = MagicMock()
    connection = engine.begin.return_value.__enter__.return_value

    ingest_data.create_staging_schema(engine)

    engine.begin.assert_called_once()
    connection.execute.assert_called_once()

    executed_query = connection.execute.call_args.args[0]

    assert str(executed_query) == (
        "CREATE SCHEMA IF NOT EXISTS staging"
    )
    
    
def test_validate_row_count_success():
    """Pass validation when actual and expected row counts match."""
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.scalar_one.return_value = 100

    ingest_data.validate_row_count(engine, "customers", 100)

    connection.execute.assert_called_once()


def test_validate_row_count_mismatch():
    """Raise an error when actual and expected row counts differ."""
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.execute.return_value.scalar_one.return_value = 95

    with pytest.raises(ValueError, match="Row count mismatch"):
        ingest_data.validate_row_count(engine, "customers", 100)
        
    
def test_load_csv_to_staging_missing_file(monkeypatch, tmp_path):
    """Raise an error when the source CSV does not exist."""
    monkeypatch.setattr(ingest_data, "RAW_DATA_DIR", tmp_path)

    engine = MagicMock()

    with pytest.raises(FileNotFoundError, match="Source CSV not found"):
        ingest_data.load_csv_to_staging(
            engine,
            "missing.csv",
            "customers",
        )

    engine.begin.assert_not_called()
    
    
def test_load_csv_to_staging_success(monkeypatch, tmp_path):
    """Load a CSV successfully and publish the staging table."""
    csv_file = tmp_path / "customers.csv"
    csv_file.touch()

    monkeypatch.setattr(ingest_data, "RAW_DATA_DIR", tmp_path)

    engine = MagicMock()
    chunk = MagicMock()
    chunk.__len__ = MagicMock(return_value=2)

    with (
        patch.object(ingest_data.pd, "read_csv", return_value=[chunk]) as mock_read_csv,
        patch.object(ingest_data, "validate_row_count") as mock_validate,
    ):
            ingest_data.load_csv_to_staging(
                engine,
                "customers.csv",
                "customers",
            )

    mock_read_csv.assert_called_once()
    chunk.to_sql.assert_called_once()
    mock_validate.assert_called_once_with(
    engine,
    "customers__load",
    2,
    )   

    engine.begin.assert_called_once()

    executed_queries = [
        str(call.args[0])
        for call in engine.begin.return_value.__enter__.return_value.execute.call_args_list
    ]

    assert any('DROP TABLE IF EXISTS "staging"."customers"' in query for query in executed_queries)
    assert any(
        'ALTER TABLE "staging"."customers__load" RENAME TO "customers"' in query
        for query in executed_queries
    )
    
    
def test_load_csv_to_staging_failure(monkeypatch, tmp_path):
    """Clean up the temporary table when CSV loading fails."""
    csv_file = tmp_path / "customers.csv"
    csv_file.touch()

    monkeypatch.setattr(ingest_data, "RAW_DATA_DIR", tmp_path)

    engine = MagicMock()
    chunk = MagicMock()
    chunk.to_sql.side_effect = RuntimeError("Database loading failed")

    with (
        patch.object(ingest_data.pd, "read_csv", return_value=[chunk]),
        pytest.raises(RuntimeError, match="Database loading failed"),
    ):
        ingest_data.load_csv_to_staging(
            engine,
            "customers.csv",
            "customers",
        )

    engine.begin.assert_called_once()

    connection = engine.begin.return_value.__enter__.return_value
    executed_query = str(connection.execute.call_args.args[0])

    assert 'DROP TABLE IF EXISTS "staging"."customers__load"' in executed_query


def test_main_success(monkeypatch):
    """Run the ingestion pipeline successfully."""
    monkeypatch.setattr(ingest_data, "validate_source_files", MagicMock())

    engine = MagicMock()

    monkeypatch.setattr(
        ingest_data,
        "create_db_engine",
        MagicMock(return_value=engine),
    )
    monkeypatch.setattr(ingest_data, "create_staging_schema", MagicMock())
    monkeypatch.setattr(ingest_data, "load_csv_to_staging", MagicMock())

    ingest_data.main()

    ingest_data.validate_source_files.assert_called_once()
    engine.connect.assert_called_once()
    ingest_data.create_staging_schema.assert_called_once_with(engine)

    assert ingest_data.load_csv_to_staging.call_count == len(
        ingest_data.CSV_FILES
    )

    engine.dispose.assert_called_once()
    
    
def test_main_disposes_engine_on_failure(monkeypatch):
    """Dispose the database engine when ingestion fails."""
    monkeypatch.setattr(ingest_data, "validate_source_files", MagicMock())

    engine = MagicMock()

    monkeypatch.setattr(
        ingest_data,
        "create_db_engine",
        MagicMock(return_value=engine),
    )
    monkeypatch.setattr(ingest_data, "create_staging_schema", MagicMock())

    mock_load = MagicMock(side_effect=RuntimeError("Loading failed"))
    monkeypatch.setattr(ingest_data, "load_csv_to_staging", mock_load)

    with pytest.raises(RuntimeError, match="Loading failed"):
        ingest_data.main()

    engine.dispose.assert_called_once()
    

def test_load_csv_to_staging_validation_failure(monkeypatch, tmp_path):
    """Clean up the temporary table when row count validation fails."""
    csv_file = tmp_path / "customers.csv"
    csv_file.touch()

    monkeypatch.setattr(ingest_data, "RAW_DATA_DIR", tmp_path)

    engine = MagicMock()
    chunk = MagicMock()
    chunk.__len__ = MagicMock(return_value=2)

    with (
        patch.object(ingest_data.pd, "read_csv", return_value=[chunk]),
        patch.object(
            ingest_data,
            "validate_row_count",
            side_effect=ValueError("Row count mismatch"),
        ),
        pytest.raises(ValueError, match="Row count mismatch"),
    ):
        ingest_data.load_csv_to_staging(
            engine,
            "customers.csv",
            "customers",
        )

    connection = engine.begin.return_value.__enter__.return_value
    executed_query = str(connection.execute.call_args.args[0])

    assert 'DROP TABLE IF EXISTS "staging"."customers__load"' in executed_query
