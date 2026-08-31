"""
Integration tests for OCR Preprocessing, Field Extraction, and Rule Engine handoff.
"""

import numpy as np
import pytest
from ocr.preprocessing.image_processor import ImagePreprocessor
from ocr.service.ocr_engine import OCREngine
from rule_engine.engine import run_rule_engine


def test_image_preprocessor_pipeline():
    preprocessor = ImagePreprocessor()
    # Create a synthetic 3-channel image (1000x800)
    synthetic_img = np.ones((1000, 800, 3), dtype=np.uint8) * 200

    processed = preprocessor.preprocess(synthetic_img)
    assert processed is not None
    assert len(processed.shape) == 2  # Grayscale
    assert processed.shape[0] > 0
    assert processed.shape[1] > 0

    # Test conversion to bytes
    img_bytes = preprocessor.to_bytes(processed)
    assert len(img_bytes) > 0


def test_ocr_to_rule_engine_compliant_flow():
    ocr_engine = OCREngine()
    lines = [
        ("Brand Premium Tea", 0.99),
        ("Net Qty: 250 g", 0.94),
        ("MRP Rs. 120.00", 0.95),
        ("Manufactured by ABC Tea Ltd", 0.91),
        ("PKD: 08/2026", 0.88),
        ("Consumer Care: 1800-123-4567", 0.85),
    ]

    ocr_input, structured_dict = ocr_engine.process_from_text_lines(lines)
    result = run_rule_engine(ocr_input)

    assert result.status == "COMPLIANT"
    assert result.score == 100
    assert result.violations == []
    assert len(result.passed_rules) == 5
    assert result.unreadable_fields == []


def test_ocr_to_rule_engine_non_compliant_flow():
    ocr_engine = OCREngine()
    # Missing MRP declaration completely
    lines = [
        ("Brand Premium Tea", 0.99),
        ("Net Qty: 250 g", 0.94),
        ("Manufactured by ABC Tea Ltd", 0.91),
        ("PKD: 08/2026", 0.88),
        ("Consumer Care: 1800-123-4567", 0.85),
    ]

    ocr_input, structured_dict = ocr_engine.process_from_text_lines(lines)
    result = run_rule_engine(ocr_input)

    assert result.status == "NON_COMPLIANT"
    violation_rule_ids = [v.rule_id for v in result.violations]
    assert "MRP_001" in violation_rule_ids
    assert result.score == 80  # 4 out of 5 passed


def test_ocr_to_rule_engine_review_required_flow():
    ocr_engine = OCREngine()
    # Packing date has low confidence (0.45 < 0.60)
    lines = [
        ("Brand Premium Tea", 0.99),
        ("Net Qty: 250 g", 0.94),
        ("MRP Rs. 120.00", 0.95),
        ("Manufactured by ABC Tea Ltd", 0.91),
        ("PKD: 08/2026", 0.45),  # Low confidence
        ("Consumer Care: 1800-123-4567", 0.85),
    ]

    ocr_input, structured_dict = ocr_engine.process_from_text_lines(lines)
    result = run_rule_engine(ocr_input)

    assert result.status == "REVIEW_REQUIRED"
    assert "packing_date" in result.unreadable_fields
    assert result.violations == []
    assert result.score == 100  # 4 applicable rules passed
