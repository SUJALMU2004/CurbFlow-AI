from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "CurbFlow AI"
    ENVIRONMENT: str = "development"
    DATABASE_URL: str = "postgresql://curbflow:curbflow_password@localhost:5432/curbflow_db"
    BACKEND_CORS_ORIGINS: str = "http://localhost:3000"
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_MB: int = 200
    MAP_PROVIDER: str = "mappls"
    MAPPLS_STATIC_KEY: str = Field(default="", repr=False)
    MAPPLS_WEB_SDK_VERSION: str = "3.0"
    MAPPLS_MAP_LAYER: str = "vector"
    MAPPLS_CLIENT_ID: str = ""
    MAPPLS_CLIENT_SECRET: str = Field(default="", repr=False)
    MAPPLS_ACCESS_TOKEN: str = Field(default="", repr=False)
    MAPPLS_TOKEN_EXPIRES_AT: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
