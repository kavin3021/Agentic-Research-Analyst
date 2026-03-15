from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # === API KEYS ===
    ANTHROPIC_API_KEY: str
    TAVILY_API_KEY: str
    LANGCHAIN_API_KEY: str = ""

    # === LANGSMITH TRACING ===
    LANGCHAIN_TRACING_V2: bool = True
    LANGCHAIN_PROJECT: str = "agentic-research-analyst"

    # === CLAUDE MODEL ===
    CLAUDE_MODEL: str = "claude-3-5-sonnet-20241022"
    MAX_THINKING_TOKENS: int = 8000
    MAX_RESPONSE_TOKENS: int = 4000

    # === STORAGE ===
    CHROMA_PERSIST_DIR: str = "./data/chroma"
    SQLITE_DB_PATH: str = "./data/research.db"
    UPLOAD_DIR: str = "./data/uploads"

    # === RAG SETTINGS ===
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    RAG_TOP_K: int = 5
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 64

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
