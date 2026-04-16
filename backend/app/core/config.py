"""
CircuLytix v2 — Application Configuration
Pydantic Settings for environment-based configuration.
"""
import json
from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional, Union


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    # --- Application ---
    APP_NAME: str = "CircuLytix v2"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # --- MongoDB ---
    MONGODB_URL: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "circulytix"

    # --- JWT Authentication ---
    JWT_SECRET_KEY: str = "circulytix-super-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # --- CORS ---
    # Accepts JSON array: '["https://a.com","https://b.com"]'
    # Or comma-separated: 'https://a.com,https://b.com'
    # Or "*" to allow all origins (development only)
    CORS_ORIGINS: list[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, list):
            return v
        if isinstance(v, str):
            v = v.strip()
            if v.startswith("["):
                try:
                    return json.loads(v)
                except json.JSONDecodeError:
                    pass
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    # --- ML Model ---
    MODEL_BUNDLE_PATH: str = "app/ml/model_bundle.joblib"
    TRAINED_ON_FU_KG: float = 1000.0

    # --- Monte Carlo ---
    MONTE_CARLO_SIMULATIONS: int = 1000

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


settings = Settings()
