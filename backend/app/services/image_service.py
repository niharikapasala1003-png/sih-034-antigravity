"""
Image Validation and Storage Service.
"""

from __future__ import annotations

import io
import uuid
from pathlib import Path
from typing import Tuple

from fastapi import HTTPException, UploadFile, status
from PIL import Image

from ..config import settings


class ImageService:
    """Handles image upload validation, security sanitization, and disk storage."""

    @staticmethod
    def validate_and_save(file: UploadFile) -> Tuple[bytes, str, Path]:
        """
        Validate file format, size, and integrity. Save to disk with UUID.

        Returns:
            - image_bytes: raw binary content
            - safe_filename: sanitized name
            - saved_path: absolute Path to stored file
        """
        filename = file.filename or "upload.jpg"
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

        if ext not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file extension '.{ext}'. Allowed formats: {', '.join(settings.ALLOWED_EXTENSIONS)}",
            )

        # Read content
        try:
            content = file.file.read()
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to read uploaded file: {str(e)}",
            )

        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty.",
            )

        # Size check
        size_mb = len(content) / (1024 * 1024)
        if size_mb > settings.MAX_UPLOAD_SIZE_MB:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size ({size_mb:.1f} MB) exceeds maximum limit of {settings.MAX_UPLOAD_SIZE_MB} MB.",
            )

        # Validate that bytes actually represent a valid readable image
        try:
            with Image.open(io.BytesIO(content)) as img:
                img.verify()
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is not a valid or readable image.",
            )

        # Generate unique storage filename
        unique_name = f"{uuid.uuid4().hex}_{filename}"
        saved_path = settings.UPLOAD_DIR / unique_name

        try:
            with open(saved_path, "wb") as f:
                f.write(content)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to persist uploaded image: {str(e)}",
            )

        return content, filename, saved_path
