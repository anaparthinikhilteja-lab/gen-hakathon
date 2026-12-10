from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AegisSwarm Emergency Response & Logistics Platform"
    api_prefix: str = "/api"
    database_url: str = "sqlite:///./aegis_swarm.db"
    redis_url: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    enable_live_weather_api: bool = True
    jwt_secret: str = "aegis-swarm-command-centre-dev-secret-key-2026-hmac256"
    jwt_algorithm: str = "HS256"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"
    simulation_tick_seconds: float = 2.5

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
