from app.config import get_settings
from app.database import is_database_available


def test_settings_load_with_defaults() -> None:
    settings = get_settings()

    assert settings.PROJECT_NAME == "CurbFlow AI"
    assert settings.MAP_PROVIDER == "mappls"
    assert settings.max_upload_bytes > 0
    assert "http://localhost:3000" in settings.cors_origins


def test_database_unavailable_does_not_raise() -> None:
    assert isinstance(is_database_available(), bool)

