"""
Backend Configuration and Environment Settings.
"""

import os
from pathlib import Path
from typing import List, Set
from pydantic import BaseModel


class Settings(BaseModel):
    PROJECT_NAME: str = "Legal Metrology Compliance Verification System"
    VERSION: str = "1.0.0"
    API_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./verifications.db")

    # File uploads
    UPLOAD_DIR: Path = Path(os.getenv("UPLOAD_DIR", "./uploads")).resolve()
    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "15"))
    ALLOWED_EXTENSIONS: Set[str] = {"jpg", "jpeg", "png", "webp", "bmp"}

    # CORS
    CORS_ORIGINS: List[str] = ["*"]

    # OCR
    OCR_GPU: bool = os.getenv("OCR_GPU", "false").lower() == "true"
    CONFIDENCE_THRESHOLD: float = 0.60


settings = Settings()

# Ensure upload directory exists
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
