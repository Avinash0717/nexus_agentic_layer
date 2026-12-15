from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    loom_api_base_url: str = "http://127.0.0.1:8000/api/v1"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.8-flash"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    loom_timeout_seconds: float = 20
    session_ttl_minutes: int = 180
    @property
    def origins(self):
        return [x.strip() for x in self.cors_origins.split(",") if x.strip()]

@lru_cache
def get_settings():
    return Settings()
