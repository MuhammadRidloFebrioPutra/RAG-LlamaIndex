from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class ConfigurationError(ValueError):
    """Konfigurasi layanan belum lengkap."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[1] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI Agent API"
    database_url: SecretStr = SecretStr("")
    sql_database_url: SecretStr = SecretStr("")
    sql_tables: str = ""
    sql_max_rows: int = Field(default=100, ge=1, le=1000)
    sql_timeout_ms: int = Field(default=10000, ge=1, le=60000)
    llm_provider: Literal["openai", "gemini"] = "openai"
    llm_model: str = "gpt-4o-mini"
    openai_api_key: SecretStr = SecretStr("")
    google_api_key: SecretStr = SecretStr("")
    embedding_model: str = "text-embedding-3-small"
    embedding_dim: int = Field(default=1536, gt=0)
    vector_table: str = Field(default="documents", pattern=r"^[a-z][a-z0-9_]*$")
    rag_top_k: int = Field(default=5, ge=1, le=20)

    @property
    def tables(self) -> list[str]:
        return [name.strip() for name in self.sql_tables.split(",") if name.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_llm():
    settings = get_settings()
    if settings.llm_provider == "gemini":
        from llama_index.llms.google_genai import GoogleGenAI

        key = settings.google_api_key.get_secret_value()
        if not key:
            raise ConfigurationError("GOOGLE_API_KEY belum diisi.")
        return GoogleGenAI(model=settings.llm_model, api_key=key, temperature=0)

    from llama_index.llms.openai import OpenAI

    key = settings.openai_api_key.get_secret_value()
    if not key:
        raise ConfigurationError("OPENAI_API_KEY belum diisi.")
    return OpenAI(model=settings.llm_model, api_key=key, temperature=0)


@lru_cache
def get_embedding():
    from llama_index.embeddings.openai import OpenAIEmbedding

    settings = get_settings()
    key = settings.openai_api_key.get_secret_value()
    if not key:
        raise ConfigurationError("OPENAI_API_KEY diperlukan untuk embedding RAG.")
    return OpenAIEmbedding(
        model=settings.embedding_model, api_key=key, dimensions=settings.embedding_dim
    )
