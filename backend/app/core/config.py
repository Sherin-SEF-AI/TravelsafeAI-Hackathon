"""
TravelSafe AI - Updated Configuration

Enterprise configuration with all services.
"""

from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # App Info
    app_name: str = "TravelSafe AI"
    app_version: str = "2.0.0"
    debug: bool = True
    environment: str = "development"
    
    # Database
    database_url: str = "postgresql+asyncpg://travelsafe:travelsafe_secure_pwd@localhost:5432/travelsafe"
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    
    # OpenAI API
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    
    # Mapbox
    mapbox_api_key: str = ""
    
    # NewsAPI
    newsapi_key: str = ""
    
    # ExchangeRate API
    exchangerate_api_key: str = ""

    # Google Translate API
    google_translate_key: str = ""
    
    # IP Geolocation API
    ipgeolocation_api_key: str = ""
    
    # AviationStack API
    aviationstack_api_key: str = ""
    
    # OpenSky Network
    opensky_client_id: str = ""
    opensky_client_secret: str = ""
    
    # Security
    secret_key: str = "change-this-in-production"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 30
    algorithm: str = "HS256"
    
    # CORS
    cors_origins: List[str] = ["http://localhost:5173", "http://localhost:3000", "http://localhost:5174", "http://localhost:5175"]
    
    # Rate Limiting
    rate_limit_per_minute: int = 60
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
