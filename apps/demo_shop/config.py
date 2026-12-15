"""Configuration for the demo shop, read from environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # env_prefix: the variable SHOP_DATABASE_URL fills `database_url`
    # extra="ignore": unrelated variables in .env don't cause errors
    model_config = SettingsConfigDict(env_prefix="SHOP_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./demo_shop.db"  # default: a local SQLite file

    # Planted bugs to switch on, comma-separated, e.g. "missing_product_crash"
    active_bugs: str = ""

    # Where to report crashes, e.g. "http://127.0.0.1:8000". Empty = reporting off.
    sentinel_url: str = ""
    environment: str = "local"  # which deployment this is: local, staging, production

    @property
    def active_bug_ids(self) -> frozenset[str]:
        """The active bug ids as a set, ignoring spaces and empty entries."""
        return frozenset(bug.strip() for bug in self.active_bugs.split(",") if bug.strip())


settings = Settings()  # one shared instance, created when the module is imported
