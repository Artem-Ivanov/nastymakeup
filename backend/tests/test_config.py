from app.config import Settings


def test_runtime_settings_do_not_require_seed_credentials() -> None:
    settings = Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        jwt_secret="local-test-secret-with-at-least-32-characters",
    )

    assert settings.database_url == "sqlite+aiosqlite:///:memory:"

