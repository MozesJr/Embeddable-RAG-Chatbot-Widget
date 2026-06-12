"""
Central application configuration.
Semua env variable di-load di sini via pydantic-settings.
"""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- General ---
    APP_NAME: str = "RAG Chatbot Widget"
    APP_ENV: str = "development"
    DEBUG: bool = True
    DEFAULT_TENANT_ID: str = "default"

    # --- CORS ---
    CORS_ALLOW_ORIGINS: str = "*"

    # --- Vector DB ---
    CHROMA_PERSIST_DIR: str = "./chroma_db"
    CHROMA_COLLECTION_NAME: str = "tenant_documents"

    # --- Embedding ---
    EMBEDDING_PROVIDER: Literal["local", "openai"] = "local"
    EMBEDDING_MODEL_LOCAL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_MODEL_OPENAI: str = "text-embedding-3-small"

    # --- LLM Provider ---
    LLM_PROVIDER: Literal["openai", "anthropic", "ollama"] = "ollama"

    OPENAI_API_KEY: str | None = None
    OPENAI_MODEL: str = "gpt-4o-mini"

    ANTHROPIC_API_KEY: str | None = None
    ANTHROPIC_MODEL: str = "claude-3-5-haiku-latest"

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1:8b"

    # --- RAG Config ---
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 80
    RETRIEVAL_TOP_K: int = 4
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_TOKENS: int = 512

    @property
    def cors_origins_list(self) -> list[str]:
        if self.CORS_ALLOW_ORIGINS.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.CORS_ALLOW_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Cached settings instance (singleton)."""
    return Settings()
