"""
Backend OCR Service Adapter.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Tuple
from ocr.service.ocr_engine import OCREngine
from rule_engine.models import OCRInput
from ..config import settings

logger = logging.getLogger("backend_ocr_service")


class BackendOCRService:
    """Provides OCR extraction interface for backend verification workflows."""

    def __init__(self):
        self.ocr_engine = OCREngine(use_gpu=settings.OCR_GPU)

    def extract_from_image_bytes(
        self,
        image_bytes: bytes,
    ) -> Tuple[OCRInput, List[Dict[str, Any]], Dict[str, Any]]:
        """
        Process image bytes through the OCR engine.

        Returns:
            - ocr_input (OCRInput)
            - raw_detections (list of detected text items)
            - structured_dict (dictionary representation of extracted fields)
        """
        return self.ocr_engine.process_image(image_bytes, preprocess=True)
