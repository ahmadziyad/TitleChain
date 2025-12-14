"""Application settings and configuration management"""

from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Application Configuration
    app_name: str = Field(default="Title Chain Automation System")
    app_version: str = Field(default="1.0.0")
    environment: str = Field(default="development")
    debug: bool = Field(default=True)
    log_level: str = Field(default="INFO")
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    api_prefix: str = Field(default="/api")
    
    # RabbitMQ Configuration
    rabbitmq_host: str = Field(default="localhost")
    rabbitmq_port: int = Field(default=5672)
    rabbitmq_user: str = Field(default="admin")
    rabbitmq_password: str = Field(default="admin123")
    rabbitmq_vhost: str = Field(default="/")
    rabbitmq_exchange: str = Field(default="title_chain_exchange")
    rabbitmq_queue_prefix: str = Field(default="title_chain")
    
    # PostgreSQL Configuration
    postgres_host: str = Field(default="localhost")
    postgres_port: int = Field(default=5432)
    postgres_db: str = Field(default="title_chain")
    postgres_user: str = Field(default="postgres")
    postgres_password: str = Field(default="postgres123")
    database_url: Optional[str] = None
    
    # Neo4j Configuration
    neo4j_uri: str = Field(default="bolt://localhost:7687")
    neo4j_user: str = Field(default="neo4j")
    neo4j_password: str = Field(default="neo4j123")
    neo4j_database: str = Field(default="neo4j")
    
    # MinIO/S3 Configuration
    minio_endpoint: str = Field(default="localhost:9000")
    minio_access_key: str = Field(default="minioadmin")
    minio_secret_key: str = Field(default="minioadmin123")
    minio_bucket: str = Field(default="title-documents")
    minio_secure: bool = Field(default=False)
    
    # OCR Configuration
    tesseract_path: str = Field(default="/usr/bin/tesseract")
    ocr_confidence_threshold: float = Field(default=0.95)
    ocr_language: str = Field(default="eng")
    
    # NLP Configuration
    spacy_model: str = Field(default="en_core_web_lg")
    nlp_confidence_threshold: float = Field(default=0.80)
    
    # Processing Configuration (Requirements 10.3, 10.4)
    max_workers: int = Field(default=4)
    processing_timeout: int = Field(default=300)
    max_retries: int = Field(default=3)
    retry_delay: int = Field(default=2)
    
    # Performance Thresholds (Requirements 10.1, 10.2)
    small_file_threshold: int = Field(default=50)
    small_file_timeout: int = Field(default=600)  # 10 minutes
    large_file_threshold: int = Field(default=200)
    large_file_timeout: int = Field(default=1800)  # 30 minutes
    
    # Security
    secret_key: str = Field(default="your-secret-key-change-in-production")
    algorithm: str = Field(default="HS256")
    access_token_expire_minutes: int = Field(default=30)
    
    # Monitoring
    enable_tracing: bool = Field(default=True)
    enable_metrics: bool = Field(default=True)
    
    @property
    def db_url(self) -> str:
        """Get database URL"""
        if self.database_url:
            return self.database_url
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )
    
    @property
    def rabbitmq_url(self) -> str:
        """Get RabbitMQ connection URL"""
        return (
            f"amqp://{self.rabbitmq_user}:{self.rabbitmq_password}"
            f"@{self.rabbitmq_host}:{self.rabbitmq_port}/{self.rabbitmq_vhost}"
        )


# Global settings instance
settings = Settings()
