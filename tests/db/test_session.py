from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy.exc import OperationalError

from app.db.session import check_database_connection, get_db, get_engine


@pytest.fixture(autouse=True)
def clear_engine_cache():
    get_engine.cache_clear()
    yield
    get_engine.cache_clear()


def test_database_connection_success():
    with patch("app.db.session.get_engine") as mock_engine:
        connection = (
            mock_engine.return_value.connect.return_value.__enter__.return_value
        )

        assert check_database_connection() is True

        connection.execute.assert_called_once()

        statement = connection.execute.call_args.args[0]
        assert str(statement) == "SELECT 1"


def test_database_connection_failure():
    with patch("app.db.session.get_engine") as mock_engine:
        mock_engine.return_value.connect.side_effect = OperationalError(
            "SELECT 1",
            {},
            Exception("Database unavailable"),
        )

        assert check_database_connection() is False


def test_database_url_not_configured():
    with patch("app.db.session.get_settings") as mock_settings:
        mock_settings.return_value.database_url = ""

        with pytest.raises(
            RuntimeError,
            match="Database URL is not configured",
        ):
            get_engine()


def test_engine_configuration():
    with (
        patch("app.db.session.get_settings") as mock_settings,
        patch("app.db.session.create_engine") as mock_create_engine,
    ):
        mock_settings.return_value.database_url = (
            "postgresql+psycopg://user:password@localhost:5433/test_db"
        )

        engine = get_engine()

        assert engine is mock_create_engine.return_value

        mock_create_engine.assert_called_once_with(
            mock_settings.return_value.database_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            pool_timeout=5,
            connect_args={"connect_timeout": 5},
        )


def test_database_session_cleanup():
    mock_session = MagicMock()

    with patch("app.db.session.get_session_factory") as mock_factory:
        mock_factory.return_value.return_value = mock_session

        generator = get_db()

        assert next(generator) is mock_session

        generator.close()

        mock_session.close.assert_called_once()


def test_database_session_cleanup_on_exception():
    mock_session = MagicMock()

    with patch("app.db.session.get_session_factory") as mock_factory:
        mock_factory.return_value.return_value = mock_session

        generator = get_db()
        next(generator)

        with pytest.raises(ValueError, match="Operation failed"):
            generator.throw(ValueError("Operation failed"))

        mock_session.close.assert_called_once()
