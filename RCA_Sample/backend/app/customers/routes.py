"""
Customer API routes.
- Create: ADMIN only
- View all: ADMIN only
- /me: CUSTOMER (auto-detect from JWT)
- Profile update: CUSTOMER (own profile only)
"""

import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.engine import get_db
from app.customers.schemas import CustomerCreate, CustomerUpdate, CustomerResponse
from app.customers.service import (
    create_customer, get_customer_by_id, get_all_customers,
    get_customer_by_user_id, update_customer_profile,
)
from app.shared.deps import get_current_user, require_role
from app.auth.models import User, UserRole
from app.customers.models import Customer

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/customers", tags=["Customers"])

_admin_only = require_role(UserRole.ADMIN)


@router.get("/me", response_model=CustomerResponse)
def get_my_customer_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get the customer profile linked to the current user. Any authenticated user."""
    try:
        return get_customer_by_user_id(db, current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/me", response_model=CustomerResponse)
def update_my_profile(
    update_data: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update the current user's customer profile."""
    try:
        customer = get_customer_by_user_id(db, current_user.id)
        return update_customer_profile(db, customer.id, update_data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_new_customer(
    customer_data: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new customer. Admin can create any; user can only create their own linked profile."""
    if current_user.role != UserRole.ADMIN:
        if customer_data.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Cannot create customer profile for another user")
        
    try:
        # Check if user already has a customer profile
        if customer_data.user_id:
            existing = db.query(Customer).filter(Customer.user_id == customer_data.user_id).first()
            if existing:
                raise HTTPException(status_code=400, detail="User already has a customer profile")

        customer = create_customer(db, customer_data, created_by=current_user.id)
        return customer
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("", response_model=List[CustomerResponse])
def list_customers(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(_admin_only),
):
    """List all customers. ADMIN only."""
    return get_all_customers(db, skip, limit)


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(_admin_only),
):
    """Get customer by ID. ADMIN only."""
    try:
        return get_customer_by_id(db, customer_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
