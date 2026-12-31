from app.config import Settings, get_settings


def test_default_settings(monkeypatch):
    for variable in (
        "APP_NAME",
        "APP_VERSION",
        "APP_ENV",
        "LOG_LEVEL",
        "API_V1_PREFIX",
    ):
        monkeypatch.delenv(variable, raising=False)

    settings = Settings(_env_file=None)

    assert settings.app_name == "Self-Healing Platform"
    assert settings.app_version == "0.1.0"
    assert settings.app_env == "development"
    assert settings.log_level == "INFO"
    assert settings.api_v1_prefix == "/api/v1"


def test_environment_variable_override(monkeypatch):
    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")

    settings = Settings(_env_file=None)

    assert settings.app_env == "testing"
    assert settings.log_level == "DEBUG"


def test_settings_cache():
    first_settings = get_settings()
    second_settings = get_settings()

    assert first_settings is second_settings
