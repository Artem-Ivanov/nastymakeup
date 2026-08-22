from functools import lru_cache

from pydantic import EmailStr, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


class Settings(AppSettings):

    database_url: str
    jwt_secret: str = Field(min_length=32)
    jwt_ttl_minutes: int = Field(default=30, gt=0)
    cookie_secure: bool = True


class SeedSettings(AppSettings):
    database_url: str
    test_user_email: EmailStr
    test_user_password: str = Field(min_length=8)


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_seed_settings() -> SeedSettings:
    return SeedSettings()
