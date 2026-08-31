"""
Label Verification Endpoints.
"""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...schemas.verification import VerificationResponse
from ...services.verification_service import VerificationService

router = APIRouter(tags=["Verification"])
verification_service = VerificationService()


@router.post("/verify-label", response_model=VerificationResponse, status_code=status.HTTP_200_OK)
def verify_label(
    file: UploadFile = File(..., description="Packaged commodity label image (JPEG/PNG/WEBP)"),
    db: Session = Depends(get_db),
):
    """
    Upload a packaged commodity label image and verify Legal Metrology compliance.

    Pipeline:
    1. Validate image format and integrity
    2. Enhance contrast and preprocess with OpenCV
    3. Run OCR text and bounding confidence extraction
    4. Extract mandatory Legal Metrology fields deterministically
    5. Evaluate rule compliance with Rule Engine
    6. Persist audit to Database
    7. Return compliance status, score, violations, and field details
    """
    return verification_service.verify_label(file=file, db=db)


@router.get("/verification/{verification_id}", response_model=VerificationResponse)
def get_verification(
    verification_id: str,
    db: Session = Depends(get_db),
):
    """Fetch previous verification audit record by ID."""
    result = verification_service.get_verification_by_id(verification_id, db)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Verification audit record with ID '{verification_id}' not found.",
        )
    return result
