from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Database
    database_url: str = "postgresql://umid:umid_secret@localhost:5432/umid_health"
    
    # Security
    secret_key: str = "changeme_in_production"
    
    # App
    app_name: str = "UMID Health API"
    debug: bool = False
    
    # WhatsApp Cloud API
    whatsapp_phone_number_id: Optional[str] = None
    whatsapp_access_token: Optional[str] = None
    
    # Stream Video (for telehealth)
    stream_api_key: Optional[str] = None
    stream_secret_key: Optional[str] = None
    
    # Detection System
    gemini_api_key: Optional[str] = None
    
    class Config:
        env_file = ".env"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
