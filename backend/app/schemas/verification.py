"""
API Request and Response schemas for Verification, Violations, and History.
"""

from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class ViolationSchema(BaseModel):
    """Details of a single Legal Metrology rule violation."""
    rule_id: str = Field(description="Rule identifier, e.g. MRP_001")
    field: str = Field(description="Commodity label field name")
    detected_value: str = Field(default="", description="Value extracted by OCR if any")
    severity: str = Field(default="MEDIUM", description="Severity level: HIGH, MEDIUM, LOW")
    reason: str = Field(description="Explanation of the legal compliance requirement")


class FieldDetailSchema(BaseModel):
    """Detailed OCR status for a specific mandatory declaration."""
    value: str = Field(default="", description="Extracted textual value")
    confidence: float = Field(default=0.0, description="OCR confidence (0.0 - 1.0)")
    status: str = Field(default="PASS", description="Field validation outcome: PASS, FAIL, UNREADABLE")


class VerificationResponse(BaseModel):
    """Full verification response returned to the inspector/client."""
    id: str = Field(description="Unique verification audit ID")
    status: str = Field(description="Overall status: COMPLIANT, NON_COMPLIANT, REVIEW_REQUIRED")
    score: int = Field(description="Compliance score percentage (0-100)")
    violations: List[ViolationSchema] = Field(default_factory=list)
    passed_rules: List[str] = Field(default_factory=list)
    unreadable_fields: List[str] = Field(default_factory=list)
    fields_detected: Dict[str, FieldDetailSchema] = Field(default_factory=dict)
    filename: Optional[str] = Field(default=None, description="Original uploaded filename")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    summary: str = Field(default="", description="Human-readable legal compliance summary")


class HistoryItemSchema(BaseModel):
    """Summary item for verification history dashboard."""
    id: str
    created_at: datetime
    filename: str
    status: str
    score: int
    violations_count: int
    unreadable_count: int


class HistoryResponse(BaseModel):
    """Paginated list of verification audit records."""
    total: int
    items: List[HistoryItemSchema]


class HealthResponse(BaseModel):
    """System health check response."""
    status: str
    service: str
    version: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
