import os
from pydantic_settings import BaseSettings
from typing import Optional, List

class Settings(BaseSettings):
    # Application settings
    APP_NAME: str = "Nexus-Shield"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = True
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    LOG_LEVEL: str = "INFO"
    
    # Database settings
    DATABASE_URL: str = "postgresql://nexus_user:nexus_pass@localhost/nexus_shield"
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    
    # Redis settings
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_CACHE_TTL: int = 300  # 5 minutes
    
    # ML Model settings
    MODEL_PATH: str = "./models"
    LSTM_MODEL_FILE: str = "mule_detection_lstm.h5"
    GRAPH_ANALYSIS_THRESHOLD: float = 0.75
    MODEL_VERSION: str = "2.0.0"
    ENSEMBLE_SIZE: int = 3
    PREDICTION_CACHE_SIZE: int = 2048
    
    # Security settings
    SECRET_KEY: str = "nexus-shield-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    CORS_ORIGINS: str = "*"
    
    # Feature flags
    ENABLE_REAL_TIME_DETECTION: bool = True
    ENABLE_GRAPH_ANALYTICS: bool = True
    ENABLE_LSTM_PREDICTION: bool = True
    ENABLE_COMMUNITY_DETECTION: bool = True
    ENABLE_TEMPORAL_ANALYSIS: bool = True
    ENABLE_PREDICTION_CACHE: bool = True
    ENABLE_AUDIT_LOG: bool = True
    
    # Monitoring / alerting settings
    MAX_TRANSACTION_HISTORY_DAYS: int = 365
    ALERT_THRESHOLD_SCORE: float = 0.8
    HIGH_RISK_THRESHOLD: float = 0.8
    MEDIUM_RISK_THRESHOLD: float = 0.5
    
    # Rate limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW_SECONDS: int = 60
    
    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MAX_CONNECTIONS: int = 100
    WS_MESSAGE_HISTORY_SIZE: int = 500
    
    class Config:
        env_file = ".env"
        case_sensitive = True

# Global settings instance
settings = Settings()