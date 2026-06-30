"""
Loan API routes.
- Apply: CUSTOMER (auto-detect from JWT)
- Approve/Reject: ADMIN only
- View pending: ADMIN only
- View own loans: CUSTOMER (auto-detect)
- View by ID: all authenticated
"""

import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.engine import get_db
from app.loans.schemas import LoanApplyRequest, LoanApproveRequest, LoanResponse, LoanDetailResponse
from app.loans.service import (
    apply_for_loan, approve_loan, get_loan_by_id,
    get_loans_by_customer, get_pending_loans, get_all_loans,
)
from app.customers.service import get_customer_by_user_id
from app.shared.deps import get_current_user, require_role
from app.auth.models import User, UserRole

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/loans", tags=["Loans"])

_admin_only = require_role(UserRole.ADMIN)


@router.post("/apply", response_model=LoanResponse, status_code=status.HTTP_201_CREATED)
def apply_loan(
    loan_data: LoanApplyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Apply for a loan. Auto-detects customer from JWT. Any authenticated user."""
    try:
        customer = get_customer_by_user_id(db, current_user.id)
        return apply_for_loan(db, loan_data, customer_id=customer.id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/my", response_model=List[LoanResponse])
def get_my_loans(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all loans for the current user's customer profile."""
    try:
        customer = get_customer_by_user_id(db, current_user.id)
        return get_loans_by_customer(db, customer.id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/pending", response_model=List[LoanResponse])
def list_pending_loans(
    db: Session = Depends(get_db),
    current_user: User = Depends(_admin_only),
):
    """List all pending loan applications. ADMIN only."""
    return get_pending_loans(db)


@router.get("/all", response_model=List[LoanResponse])
def list_all_loans(
    db: Session = Depends(get_db),
    current_user: User = Depends(_admin_only),
):
    """List all loans. ADMIN only."""
    return get_all_loans(db)


@router.post("/approve/{loan_id}", response_model=LoanResponse)
def approve_reject_loan(
    loan_id: int,
    approval: LoanApproveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(_admin_only),
):
    """Approve or reject a pending loan. ADMIN only."""
    try:
        return approve_loan(
            db, loan_id,
            approved=approval.approved,
            remarks=approval.remarks,
            approved_by=current_user.id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/{loan_id}", response_model=LoanDetailResponse)
def get_loan(
    loan_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get loan details with EMI schedule. All authenticated users."""
    try:
        return get_loan_by_id(db, loan_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/customer/{customer_id}", response_model=List[LoanResponse])
def get_customer_loans(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all loans for a specific customer. All authenticated users."""
    return get_loans_by_customer(db, customer_id)
