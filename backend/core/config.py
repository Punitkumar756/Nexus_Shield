import os
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Application settings
    APP_NAME: str = "Nexus-Shield"
    DEBUG: bool = True
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    
    # Database settings
    DATABASE_URL: str = "postgresql://nexus_user:nexus_pass@localhost/nexus_shield"
    
    # Redis settings
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # ML Model settings
    MODEL_PATH: str = "./models"
    LSTM_MODEL_FILE: str = "mule_detection_lstm.h5"
    GRAPH_ANALYSIS_THRESHOLD: float = 0.75
    
    # Security settings
    SECRET_KEY: str = "nexus-shield-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Feature flags
    ENABLE_REAL_TIME_DETECTION: bool = True
    ENABLE_GRAPH_ANALYTICS: bool = True
    ENABLE_LSTM_PREDICTION: bool = True
    
    # Monitoring settings
    MAX_TRANSACTION_HISTORY_DAYS: int = 365
    ALERT_THRESHOLD_SCORE: float = 0.8
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Global settings instance
settings = Settings()