"""应用配置模块."""

from pathlib import Path

from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """应用配置类."""

    app_name: str = "MCP Gateway"
    debug: bool = True
    database_url: str = f"sqlite+aiosqlite:///{BASE_DIR}/mcp_gateway.db"
    secret_key: str = "your-secret-key-change-in-production"

    class Config:
        env_file = ".env"


settings = Settings()
