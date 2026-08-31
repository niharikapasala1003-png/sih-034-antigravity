"""
OCR Engine Service.

Integrates Image Preprocessing, EasyOCR Text Recognition, and Deterministic
Field Extraction to generate structured OCRInput compliant with the Legal Metrology
Rule Engine contract.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
from PIL import Image

try:
    from ..preprocessing.image_processor import ImagePreprocessor
    from ..extraction.field_extractor import FieldExtractor, ExtractedField
except (ImportError, ValueError):
    from ocr.preprocessing.image_processor import ImagePreprocessor
    from ocr.extraction.field_extractor import FieldExtractor, ExtractedField

try:
    from rule_engine.models import OCRInput, OCRField
except (ImportError, ValueError):
    import sys
    sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
    from rule_engine.models import OCRInput, OCRField

logger = logging.getLogger("ocr_service")


class OCREngine:
    """Orchestrator for Preprocessing -> Text Detection -> Field Extraction."""

    def __init__(self, languages: Optional[List[str]] = None, use_gpu: bool = False):
        self.languages = languages or ["en"]
        self.use_gpu = use_gpu
        self.preprocessor = ImagePreprocessor()
        self.extractor = FieldExtractor()
        self._reader = None

    @property
    def reader(self):
        """Lazy-loaded EasyOCR reader instance."""
        if self._reader is None:
            try:
                import easyocr
                logger.info(f"Initializing EasyOCR reader (languages={self.languages}, gpu={self.use_gpu})...")
                self._reader = easyocr.Reader(self.languages, gpu=self.use_gpu)
            except Exception as e:
                logger.warning(f"EasyOCR could not be loaded: {e}. Falling back to heuristic OCR mode.")
                self._reader = False
        return self._reader

    def recognize_text(
        self,
        image_input: Union[bytes, str, Path, np.ndarray, Image.Image],
        preprocess: bool = True,
    ) -> List[Tuple[Any, str, float]]:
        """
        Run OCR on an image and return raw bounding boxes, text, and confidence scores.
        Returns: List of (bbox, text, confidence)
        """
        if preprocess:
            processed_img = self.preprocessor.preprocess(image_input)
        else:
            processed_img = self.preprocessor.load_image(image_input)

        if self.reader is False or self.reader is None:
            # When EasyOCR is not installed or unavailable, return empty list
            return []

        try:
            results = self.reader.readtext(processed_img)
            # EasyOCR returns list of (bbox, text, prob)
            formatted = []
            for item in results:
                if len(item) == 3:
                    bbox, text, conf = item
                    formatted.append((bbox, str(text).strip(), float(conf)))
            return formatted
        except Exception as e:
            logger.error(f"Error during OCR execution: {e}")
            return []

    def extract_structured_fields(
        self,
        raw_ocr_results: List[Tuple[Any, str, float]],
    ) -> Tuple[Dict[str, ExtractedField], OCRInput]:
        """
        Extract mandatory Legal Metrology fields from raw OCR output and
        format as structured OCRInput.
        """
        lines_with_conf = [(text, conf) for _, text, conf in raw_ocr_results]
        extracted = self.extractor.extract_from_lines(lines_with_conf)
        contract_dict = self.extractor.to_ocr_input_dict(extracted)
        ocr_input = OCRInput(**contract_dict)
        return extracted, ocr_input

    @staticmethod
    def _sanitize_bbox(bbox: Any) -> List[Any]:
        """Convert numpy integers/floats in bounding box to standard Python floats."""
        if bbox is None:
            return []
        if isinstance(bbox, (list, tuple, np.ndarray)):
            sanitized = []
            for pt in bbox:
                if isinstance(pt, (list, tuple, np.ndarray)):
                    sanitized.append([float(x) for x in pt])
                else:
                    sanitized.append(float(pt))
            return sanitized
        return []

    def process_image(
        self,
        image_input: Union[bytes, str, Path, np.ndarray, Image.Image],
        preprocess: bool = True,
    ) -> Tuple[OCRInput, List[Dict[str, Any]], Dict[str, Any]]:
        """
        Complete OCR execution pipeline:
        Image -> Preprocessing -> OCR text -> Field Extraction -> OCRInput

        Returns:
            - ocr_input (OCRInput model matching Rule Engine contract)
            - raw_detections (list of dicts with text, confidence, bbox)
            - structured_dict (raw JSON dict of extracted fields)
        """
        raw_results = self.recognize_text(image_input, preprocess=preprocess)

        raw_detections = [
            {
                "text": str(text),
                "confidence": round(float(conf), 3),
                "bbox": self._sanitize_bbox(bbox),
            }
            for bbox, text, conf in raw_results
        ]

        extracted, ocr_input = self.extract_structured_fields(raw_results)
        structured_dict = self.extractor.to_ocr_input_dict(extracted)

        return ocr_input, raw_detections, structured_dict

    def process_from_text_lines(
        self,
        lines: List[Tuple[str, float]],
    ) -> Tuple[OCRInput, Dict[str, Any]]:
        """
        Directly extract fields from pre-tokenized (text, confidence) lines.
        Useful for automated unit tests, fixtures, and fast simulation.
        """
        dummy_raw = [([], text, conf) for text, conf in lines]
        extracted, ocr_input = self.extract_structured_fields(dummy_raw)
        structured_dict = self.extractor.to_ocr_input_dict(extracted)
        return ocr_input, structured_dict
