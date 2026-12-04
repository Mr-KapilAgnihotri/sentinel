"""Configuration for the demo shop, read from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # env_prefix: the variable SHOP_DATABASE_URL fills `database_url`
    # extra="ignore": unrelated variables in .env don't cause errors
    model_config = SettingsConfigDict(env_prefix="SHOP_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./demo_shop.db"  # default: a local SQLite file


settings = Settings()  # one shared instance, created when the module is imported
