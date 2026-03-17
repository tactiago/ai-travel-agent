from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    tavily_api_key: str

    redis_url: str = "redis://localhost:6379"
    postgres_url: str = "postgresql+psycopg://blis:blis_secret@localhost:5432/blis_ai"

    log_level: str = "INFO"
    log_format: str = "console"

    rag_chunk_size: int = 800
    rag_chunk_overlap: int = 200
    rag_top_k: int = 4


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


class _SettingsProxy:
    """Lazy proxy that defers Settings instantiation until first attribute access."""

    def __getattr__(self, name: str) -> object:
        return getattr(get_settings(), name)


settings: Settings = _SettingsProxy()  # type: ignore[assignment]
