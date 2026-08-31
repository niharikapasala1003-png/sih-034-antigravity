"""
Legal Metrology Rule Engine Package.
"""

from .engine import run_rule_engine, load_rules
from .models import OCRField, OCRInput, Violation, ComplianceResult
from .validator import validate_presence_field, CONFIDENCE_THRESHOLD, PASS, FAIL, UNREADABLE
from .scorer import calculate_score

__all__ = [
    "run_rule_engine",
    "load_rules",
    "OCRField",
    "OCRInput",
    "Violation",
    "ComplianceResult",
    "validate_presence_field",
    "CONFIDENCE_THRESHOLD",
    "PASS",
    "FAIL",
    "UNREADABLE",
    "calculate_score",
]
