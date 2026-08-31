"""
Verification History Endpoints.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ...db.session import get_db
from ...schemas.verification import HistoryResponse
from ...services.verification_service import VerificationService

router = APIRouter(tags=["History"])
verification_service = VerificationService()


@router.get("/verifications", response_model=HistoryResponse)
def get_verifications(
    limit: int = Query(default=20, ge=1, le=100, description="Max records to return"),
    offset: int = Query(default=0, ge=0, description="Records to skip"),
    db: Session = Depends(get_db),
):
    """Retrieve paginated verification audit history."""
    return verification_service.get_history(db=db, limit=limit, offset=offset)
