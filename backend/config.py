"""Configuration settings for the Insurance Claims Processing System."""
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Application settings."""
    
    # App Settings
    APP_NAME: str = "AI Claims Processing System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./claims.db"
    
    # AI Provider Configuration
    # Set AI_PROVIDER to "openai", "groq", or "azure"
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "groq")  # Options: groq, openai, azure
    
    # OpenAI API (paid, but has free trial credits)
    OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    
    # Groq API (FREE!)
    GROQ_API_KEY: Optional[str] = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = "llama-3.1-70b-versatile"  # Free and powerful!
    
    # Azure OpenAI API (with Vision support)
    AZURE_OPENAI_API_KEY: Optional[str] = os.getenv("AZURE_OPENAI_API_KEY", "")
    AZURE_OPENAI_ENDPOINT: Optional[str] = os.getenv("AZURE_OPENAI_ENDPOINT", "")
    AZURE_OPENAI_DEPLOYMENT: str = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4")
    AZURE_OPENAI_API_VERSION: str = os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview")
    
    # JWT Settings
    SECRET_KEY: str = "your-secret-key-change-in-production-abc123xyz789"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # File Upload Settings
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_EXTENSIONS: list = [".pdf", ".png", ".jpg", ".jpeg", ".docx", ".xlsx"]
    UPLOAD_DIR: str = "./uploads"
    
    # Email Settings
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    
    # Fraud Detection Thresholds
    FRAUD_RISK_THRESHOLD: float = 0.7
    AUTO_APPROVE_THRESHOLD: float = 0.3
    
    # Compliance Settings
    REGULATORY_STANDARDS: list = ["HIPAA", "GDPR", "SOX", "PCI-DSS"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()

