from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///skillshog.db"
    database_url_sync: str = "sqlite:///skillshog.db"
    openai_api_key: str = ""
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    debug: bool = False

    model_config = {"env_prefix": "SKILLSHOG_", "env_file": ".env"}


settings = Settings()
