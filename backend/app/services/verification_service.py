"""
Verification Orchestration Service.

Coordinates Image Validation -> OCR -> Rule Engine -> Database Persistence -> Audit Report.
"""

from __future__ import annotations

import json
import uuid
from typing import Dict, List, Optional
from fastapi import UploadFile
from sqlalchemy.orm import Session

from rule_engine.engine import run_rule_engine
from rule_engine.models import ComplianceResult, OCRInput
from rule_engine.validator import CONFIDENCE_THRESHOLD, PASS, FAIL, UNREADABLE, validate_presence_field

from ..db.models import VerificationRecord, VerificationFieldRecord, ViolationRecord
from ..schemas.verification import (
    FieldDetailSchema,
    HistoryItemSchema,
    HistoryResponse,
    VerificationResponse,
    ViolationSchema,
)
from .image_service import ImageService
from .ocr_service import BackendOCRService


class VerificationService:
    """Core verification service for Legal Metrology compliance."""

    def __init__(self):
        self.image_service = ImageService()
        self.ocr_service = BackendOCRService()

    def verify_label(self, file: UploadFile, db: Session) -> VerificationResponse:
        """
        Execute end-to-end verification pipeline:
        1. Validate & store image
        2. Run OCR & extract fields
        3. Execute Rule Engine
        4. Persist to DB
        5. Return structured response
        """
        # 1. Image Validation and Storage
        image_bytes, original_filename, saved_path = self.image_service.validate_and_save(file)

        # 2. OCR and Field Extraction
        ocr_input, raw_detections, structured_dict = self.ocr_service.extract_from_image_bytes(image_bytes)

        # 3. Rule Engine Execution
        compliance_result: ComplianceResult = run_rule_engine(ocr_input)

        # 4. Generate Summary Text
        summary = self._generate_summary(compliance_result)

        # 5. Database Persistence
        verification_id = str(uuid.uuid4())
        record = VerificationRecord(
            id=verification_id,
            filename=original_filename,
            image_path=str(saved_path),
            status=compliance_result.status,
            score=compliance_result.score,
            passed_rules_json=json.dumps(compliance_result.passed_rules),
            unreadable_fields_json=json.dumps(compliance_result.unreadable_fields),
            raw_ocr_json=json.dumps(raw_detections),
            summary=summary,
        )
        db.add(record)

        # Persist extracted fields
        for field_name, ocr_field in ocr_input.fields.items():
            field_rec = VerificationFieldRecord(
                verification_id=verification_id,
                field_name=field_name,
                detected_value=ocr_field.value or "",
                confidence=float(ocr_field.confidence),
            )
            db.add(field_rec)

        # Persist violations
        for viol in compliance_result.violations:
            viol_rec = ViolationRecord(
                verification_id=verification_id,
                rule_id=viol.rule_id,
                field_name=viol.field,
                detected_value=viol.detected_value,
                severity=viol.severity,
                reason=viol.reason,
            )
            db.add(viol_rec)

        db.commit()
        db.refresh(record)

        # 6. Build response
        return self._format_response(record, compliance_result, ocr_input)

    def get_verification_by_id(self, verification_id: str, db: Session) -> Optional[VerificationResponse]:
        """Fetch past verification audit by ID."""
        record = db.query(VerificationRecord).filter(VerificationRecord.id == verification_id).first()
        if not record:
            return None

        # Reconstruct fields and violations
        fields_detected: Dict[str, FieldDetailSchema] = {}
        for f in record.fields:
            status_val = PASS
            if f.field_name in record.unreadable_fields:
                status_val = UNREADABLE
            elif any(v.field_name == f.field_name for v in record.violations):
                status_val = FAIL

            fields_detected[f.field_name] = FieldDetailSchema(
                value=f.detected_value,
                confidence=round(f.confidence, 2),
                status=status_val,
            )

        violations_schemas = [
            ViolationSchema(
                rule_id=v.rule_id,
                field=v.field_name,
                detected_value=v.detected_value,
                severity=v.severity,
                reason=v.reason,
            )
            for v in record.violations
        ]

        return VerificationResponse(
            id=record.id,
            status=record.status,
            score=record.score,
            violations=violations_schemas,
            passed_rules=record.passed_rules,
            unreadable_fields=record.unreadable_fields,
            fields_detected=fields_detected,
            filename=record.filename,
            created_at=record.created_at,
            summary=record.summary or "",
        )

    def get_history(self, db: Session, limit: int = 50, offset: int = 0) -> HistoryResponse:
        """Fetch paginated verification history."""
        total = db.query(VerificationRecord).count()
        records = (
            db.query(VerificationRecord)
            .order_by(VerificationRecord.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

        items = [
            HistoryItemSchema(
                id=r.id,
                created_at=r.created_at,
                filename=r.filename,
                status=r.status,
                score=r.score,
                violations_count=len(r.violations),
                unreadable_count=len(r.unreadable_fields),
            )
            for r in records
        ]

        return HistoryResponse(total=total, items=items)

    @staticmethod
    def _generate_summary(res: ComplianceResult) -> str:
        """Create a clear human-readable legal metrology summary."""
        if res.status == "COMPLIANT":
            return "All mandatory Legal Metrology packaged commodity declarations are present and verified."
        elif res.status == "NON_COMPLIANT":
            viols = ", ".join([f"{v.field.upper()} ({v.rule_id})" for v in res.violations])
            return f"Non-compliance detected. Missing/invalid mandatory declarations: {viols}."
        elif res.status == "REVIEW_REQUIRED":
            unreadable = ", ".join([f.upper() for f in res.unreadable_fields])
            return f"Some declarations ({unreadable}) could not be confidently read due to image quality. Rescan or manual verification required."
        return "Verification completed."

    @staticmethod
    def _format_response(
        record: VerificationRecord,
        compliance_result: ComplianceResult,
        ocr_input: OCRInput,
    ) -> VerificationResponse:
        """Format domain model into API response schema."""
        fields_detected: Dict[str, FieldDetailSchema] = {}
        for field_name, ocr_field in ocr_input.fields.items():
            outcome = validate_presence_field(field_name, ocr_field)
            fields_detected[field_name] = FieldDetailSchema(
                value=ocr_field.value or "",
                confidence=round(float(ocr_field.confidence), 2),
                status=outcome,
            )

        violations_schemas = [
            ViolationSchema(
                rule_id=v.rule_id,
                field=v.field,
                detected_value=v.detected_value,
                severity=v.severity,
                reason=v.reason,
            )
            for v in compliance_result.violations
        ]

        return VerificationResponse(
            id=record.id,
            status=compliance_result.status,
            score=compliance_result.score,
            violations=violations_schemas,
            passed_rules=compliance_result.passed_rules,
            unreadable_fields=compliance_result.unreadable_fields,
            fields_detected=fields_detected,
            filename=record.filename,
            created_at=record.created_at,
            summary=record.summary or "",
        )
