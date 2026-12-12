from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "SAMJHLY API"
    environment: str = "development"
    allowed_origins: str = "http://localhost:5173"
    max_upload_mb: int = 20

    nvidia_api_key: str = ""
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_llm_model: str = "nvidia/nemotron-3.5-bolt-e4b"
    nvidia_embed_model: str = "nvidia/nemotron-3.5-embed-1b"
    embed_dim: int = 1024
    # PROVISIONAL values. They are replaced after running scripts/calibrate_threshold.py.
    similarity_strong: float = 0.40
    similarity_weak: float = 0.27

    database_url: str = ""
    supabase_url: str = ""
    supabase_service_key: str = ""
    supabase_bucket: str = "documents"

    @property
    def allowed_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()