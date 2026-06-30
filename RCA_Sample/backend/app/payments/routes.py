"""
Payment API routes.
"""

import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.engine import get_db
from app.payments.schemas import PaymentProcessRequest, PaymentResponse
from app.payments.service import process_payment, get_payments_by_loan, get_payments_by_customer
from app.customers.service import get_customer_by_user_id
from app.shared.deps import get_current_user
from app.auth.models import User

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/payments", tags=["Payments"])


@router.get("/my", response_model=List[PaymentResponse])
def get_my_payments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all payments for the current user's loans."""
    try:
        customer = get_customer_by_user_id(db, current_user.id)
        return get_payments_by_customer(db, customer.id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/process/{loan_id}", response_model=PaymentResponse)
def process_loan_payment(
    loan_id: int,
    payment_data: PaymentProcessRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Process an EMI payment for a loan."""
    try:
        return process_payment(db, loan_id, payment_data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{loan_id}", response_model=List[PaymentResponse])
def get_loan_payments(
    loan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all payments for a loan."""
    return get_payments_by_loan(db, loan_id)
