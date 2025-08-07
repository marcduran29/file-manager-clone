import os
from functools import lru_cache
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    mongo_uri: str = os.getenv("MONGO_URI", "mongodb://admin:password123@mongodb:27017/")
    minio_endpoint: str = os.getenv("MINIO_ENDPOINT", "minio:9000")
    minio_access_key: str = os.getenv("MINIO_ROOT_USER", "minioadmin")
    minio_secret_key: str = os.getenv("MINIO_ROOT_PASSWORD", "minioadmin123")
    minio_bucket_name: str = os.getenv("MINIO_BUCKET_NAME", "files")
    backend_host: str = os.getenv("BACKEND_HOST", "0.0.0.0")
    backend_port: int = int(os.getenv("BACKEND_PORT", "8000"))
    allowed_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:51173",
        "http://127.0.0.1:51173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]
    
    # JWT settings
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "your-secret-key-here-change-in-production")
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days

@lru_cache()
def get_settings() -> Settings:
    return Settings()
