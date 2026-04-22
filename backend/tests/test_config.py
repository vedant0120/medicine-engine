from app.config import Settings


def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@db:5432/test")
    monkeypatch.setenv("TYPESENSE_PORT", "9999")
    s = Settings(_env_file=None)
    assert s.DATABASE_URL == "postgresql+asyncpg://u:p@db:5432/test"
    assert s.TYPESENSE_PORT == 9999


def test_settings_defaults():
    s = Settings(
        _env_file=None,
        DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/medicine_engine",
    )
    assert s.REDIS_URL == "redis://localhost:6379/0"
    assert s.DEBUG is False
    assert s.TYPESENSE_HOST == "localhost"
    assert s.TYPESENSE_PORT == 8108
