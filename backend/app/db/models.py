"""
SQLAlchemy ORM models for Verification, Fields, and Violations.
"""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .session import Base


class VerificationRecord(Base):
    """Stores full record of an inspector label verification."""

    __tablename__ = "verifications"

    id = Column(String(36), primary_key=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    filename = Column(String(255), nullable=False)
    image_path = Column(String(500), nullable=True)
    status = Column(String(50), nullable=False, index=True)  # COMPLIANT, NON_COMPLIANT, REVIEW_REQUIRED
    score = Column(Integer, nullable=False, default=0)
    passed_rules_json = Column(Text, nullable=False, default="[]")
    unreadable_fields_json = Column(Text, nullable=False, default="[]")
    raw_ocr_json = Column(Text, nullable=True, default="[]")
    summary = Column(Text, nullable=True)

    # Relationships
    fields = relationship(
        "VerificationFieldRecord",
        back_populates="verification",
        cascade="all, delete-orphan",
        order_by="VerificationFieldRecord.id",
    )
    violations = relationship(
        "ViolationRecord",
        back_populates="verification",
        cascade="all, delete-orphan",
        order_by="ViolationRecord.id",
    )

    @property
    def passed_rules(self) -> List[str]:
        try:
            return json.loads(self.passed_rules_json or "[]")
        except Exception:
            return []

    @passed_rules.setter
    def passed_rules(self, val: List[str]):
        self.passed_rules_json = json.dumps(val or [])

    @property
    def unreadable_fields(self) -> List[str]:
        try:
            return json.loads(self.unreadable_fields_json or "[]")
        except Exception:
            return []

    @unreadable_fields.setter
    def unreadable_fields(self, val: List[str]):
        self.unreadable_fields_json = json.dumps(val or [])


class VerificationFieldRecord(Base):
    """Stores individual extracted field details and OCR confidence scores."""

    __tablename__ = "verification_fields"

    id = Column(Integer, primary_key=True, autoincrement=True)
    verification_id = Column(String(36), ForeignKey("verifications.id", ondelete="CASCADE"), nullable=False, index=True)
    field_name = Column(String(50), nullable=False)
    detected_value = Column(String(500), nullable=False, default="")
    confidence = Column(Float, nullable=False, default=0.0)

    verification = relationship("VerificationRecord", back_populates="fields")


class ViolationRecord(Base):
    """Stores specific rule violation flags identified by the Rule Engine."""

    __tablename__ = "violations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    verification_id = Column(String(36), ForeignKey("verifications.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_id = Column(String(50), nullable=False)
    field_name = Column(String(50), nullable=False)
    detected_value = Column(String(500), nullable=False, default="")
    severity = Column(String(20), nullable=False, default="MEDIUM")
    reason = Column(Text, nullable=False)

    verification = relationship("VerificationRecord", back_populates="violations")
