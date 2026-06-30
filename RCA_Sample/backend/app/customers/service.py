"""
Customer service for customer onboarding operations.
"""

import logging
from sqlalchemy.orm import Session
from app.customers.models import Customer
from app.customers.schemas import CustomerCreate, CustomerUpdate

logger = logging.getLogger(__name__)


def create_customer(db: Session, customer_data: CustomerCreate, created_by: int = None) -> Customer:
    """Create a new customer record."""
    # Check for duplicate email
    existing = db.query(Customer).filter(Customer.email == customer_data.email).first()
    if existing:
        raise ValueError("Customer with this email already exists")

    customer = Customer(
        user_id=customer_data.user_id,
        first_name=customer_data.first_name,
        last_name=customer_data.last_name,
        email=customer_data.email,
        phone=customer_data.phone,
        date_of_birth=customer_data.date_of_birth,
        address=customer_data.address,
        city=customer_data.city,
        state=customer_data.state,
        pincode=customer_data.pincode,
        monthly_income=customer_data.monthly_income,
        employment_type=customer_data.employment_type,
        company_name=customer_data.company_name,
        created_by=created_by,
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)
    logger.info(f"Customer created: {customer.first_name} {customer.last_name} (ID: {customer.id})")
    return customer


def get_customer_by_id(db: Session, customer_id: int) -> Customer:
    """Retrieve a customer by ID."""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise ValueError(f"Customer with ID {customer_id} not found")
    return customer


def get_customer_by_user_id(db: Session, user_id: int) -> Customer:
    """Retrieve a customer by their linked user ID."""
    customer = db.query(Customer).filter(Customer.user_id == user_id).first()
    if not customer:
        raise ValueError(f"No customer profile found for this user")
    return customer


def update_customer_profile(db: Session, customer_id: int, update_data: CustomerUpdate) -> Customer:
    """Update customer profile fields."""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise ValueError(f"Customer with ID {customer_id} not found")

    update_dict = update_data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(customer, field, value)

    db.commit()
    db.refresh(customer)
    logger.info(f"Customer profile updated: {customer.first_name} {customer.last_name} (ID: {customer.id})")
    return customer


def get_all_customers(db: Session, skip: int = 0, limit: int = 100):
    """Retrieve all customers with pagination."""
    return db.query(Customer).offset(skip).limit(limit).all()
