"""
Credit score API routes.
Restricted to ADMIN and LOAN_OFFICER roles.
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.engine import get_db
from app.credit.schemas import CreditScoreResponse
from app.credit.service import generate_credit_score, get_credit_score
from app.shared.deps import require_role
from app.auth.models import User, UserRole

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/credit", tags=["Credit Score"])

_admin_only = require_role(UserRole.ADMIN)


@router.post("/generate/{customer_id}", response_model=CreditScoreResponse)
def generate_score(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_admin_only),
):
    """Generate credit score for a customer. ADMIN or LOAN_OFFICER only."""
    try:
        return generate_credit_score(db, customer_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{customer_id}", response_model=CreditScoreResponse)
def get_score(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_admin_only),
):
    """Get credit score for a customer. ADMIN or LOAN_OFFICER only."""
    try:
        return get_credit_score(db, customer_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
