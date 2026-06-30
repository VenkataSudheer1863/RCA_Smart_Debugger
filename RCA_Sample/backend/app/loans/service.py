"""
Loan service with EMI calculation, eligibility checks, and loan processing.
Now supports two-step flow:
  1. Customer applies → status = PENDING (with eligibility pre-checks)
  2. Admin approves → status = APPROVED → auto-disburse with EMI schedule
"""

import logging
from datetime import datetime, date, timedelta
from sqlalchemy.orm import Session

from app.loans.models import Loan, EMISchedule, LoanStatus
from app.loans.schemas import LoanApplyRequest
from app.customers.models import Customer
from app.kyc.models import KYCRecord, KYCStatus
from app.credit.models import CreditScore
from app.notifications.service import emit_event

logger = logging.getLogger(__name__)

# Business rule constants
MIN_CREDIT_SCORE = 650
MAX_LOAN_MULTIPLIER = 50  # Max loan = 50x monthly income
MAX_EMI_INCOME_RATIO = 0.40  # EMI should not exceed 40% of monthly income


def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> float:
    """
    Calculate EMI using standard formula:
    EMI = [P * R * (1+R)^N] / [(1+R)^N - 1]
    """
    monthly_rate = annual_rate / 12 / 100
    if monthly_rate == 0:
        return principal / tenure_months

    power = (1 + monthly_rate) ** tenure_months
    emi = (principal * monthly_rate * power) / (power - 1)
    return round(emi, 2)


def generate_emi_schedule(
    db: Session, loan_id: int, principal: float, annual_rate: float,
    tenure_months: int, emi_amount: float, start_date: date = None
):
    """Generate the complete EMI amortization schedule."""
    if start_date is None:
        start_date = date.today()

    monthly_rate = annual_rate / 12 / 100
    balance = principal
    schedules = []

    for month in range(1, tenure_months + 1):
        interest_component = round(balance * monthly_rate, 2)
        principal_component = round(emi_amount - interest_component, 2)

        if month == tenure_months:
            principal_component = round(balance, 2)
            emi_adjusted = principal_component + interest_component
        else:
            emi_adjusted = emi_amount

        balance = round(balance - principal_component, 2)
        if balance < 0:
            balance = 0

        due_date = start_date + timedelta(days=30 * month)

        schedule = EMISchedule(
            loan_id=loan_id,
            emi_number=month,
            due_date=due_date,
            emi_amount=round(emi_adjusted, 2),
            principal_component=principal_component,
            interest_component=interest_component,
            outstanding_balance=balance,
            status="PENDING",
        )
        schedules.append(schedule)

    db.add_all(schedules)
    db.commit()
    logger.info(f"EMI schedule generated for loan {loan_id}: {tenure_months} installments")
    return schedules


def apply_for_loan(db: Session, loan_data: LoanApplyRequest, customer_id: int) -> Loan:
    """
    Customer applies for a loan. Eligibility checks are performed.
    If eligible → status = PENDING (awaiting admin approval).
    If ineligible → status = REJECTED immediately.
    """
    # 1. Check customer exists
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise ValueError(f"Customer with ID {customer_id} not found")

    # 2. Check KYC approved
    kyc = db.query(KYCRecord).filter(
        KYCRecord.customer_id == customer_id,
        KYCRecord.status == KYCStatus.APPROVED,
    ).first()
    if not kyc:
        raise ValueError("KYC must be APPROVED before applying for a loan")

    # 3. Check credit score
    credit = db.query(CreditScore).filter(CreditScore.customer_id == customer_id).first()
    if not credit:
        raise ValueError("Credit score must be generated before applying for a loan")

    # Calculate EMI
    emi_amount = calculate_emi(loan_data.loan_amount, loan_data.interest_rate, loan_data.tenure_months)
    total_payable = round(emi_amount * loan_data.tenure_months, 2)
    total_interest = round(total_payable - loan_data.loan_amount, 2)

    # Credit score check
    if credit.score < MIN_CREDIT_SCORE:
        loan = Loan(
            customer_id=customer_id,
            loan_amount=loan_data.loan_amount,
            interest_rate=loan_data.interest_rate,
            tenure_months=loan_data.tenure_months,
            emi_amount=emi_amount,
            total_payable=total_payable,
            total_interest=total_interest,
            status=LoanStatus.REJECTED,
            purpose=loan_data.purpose,
            rejection_reason=f"Credit score {credit.score} is below minimum {MIN_CREDIT_SCORE}",
        )
        db.add(loan)
        db.commit()
        db.refresh(loan)
        return loan

    # Max loan amount check
    max_loan = customer.monthly_income * MAX_LOAN_MULTIPLIER
    if loan_data.loan_amount > max_loan:
        loan = Loan(
            customer_id=customer_id,
            loan_amount=loan_data.loan_amount,
            interest_rate=loan_data.interest_rate,
            tenure_months=loan_data.tenure_months,
            emi_amount=emi_amount,
            total_payable=total_payable,
            total_interest=total_interest,
            status=LoanStatus.REJECTED,
            purpose=loan_data.purpose,
            rejection_reason=f"Loan amount ₹{loan_data.loan_amount} exceeds maximum ₹{max_loan} (50x monthly income)",
        )
        db.add(loan)
        db.commit()
        db.refresh(loan)
        return loan

    # EMI affordability check
    max_emi = customer.monthly_income * MAX_EMI_INCOME_RATIO
    if emi_amount > max_emi:
        loan = Loan(
            customer_id=customer_id,
            loan_amount=loan_data.loan_amount,
            interest_rate=loan_data.interest_rate,
            tenure_months=loan_data.tenure_months,
            emi_amount=emi_amount,
            total_payable=total_payable,
            total_interest=total_interest,
            status=LoanStatus.REJECTED,
            purpose=loan_data.purpose,
            rejection_reason=f"EMI ₹{emi_amount} exceeds 40% of monthly income (₹{max_emi})",
        )
        db.add(loan)
        db.commit()
        db.refresh(loan)
        return loan

    # All checks passed — set to PENDING for admin approval
    loan = Loan(
        customer_id=customer_id,
        loan_amount=loan_data.loan_amount,
        interest_rate=loan_data.interest_rate,
        tenure_months=loan_data.tenure_months,
        emi_amount=emi_amount,
        total_payable=total_payable,
        total_interest=total_interest,
        status=LoanStatus.PENDING,
        purpose=loan_data.purpose,
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)

    emit_event("LOAN_APPLIED", {"loan_id": loan.id, "customer_id": customer_id})
    logger.info(f"Loan application submitted: ID={loan.id}, Amount=₹{loan_data.loan_amount}, Status=PENDING")
    return loan


def approve_loan(db: Session, loan_id: int, approved: bool, remarks: str = None, approved_by: int = None) -> Loan:
    """Admin approves or rejects a pending loan. If approved, auto-disburse and generate EMI schedule."""
    loan = db.query(Loan).filter(Loan.id == loan_id).first()
    if not loan:
        raise ValueError(f"Loan with ID {loan_id} not found")

    if loan.status != LoanStatus.PENDING:
        raise ValueError(f"Loan is not in PENDING state (current: {loan.status.value})")

    if not approved:
        loan.status = LoanStatus.REJECTED
        loan.rejection_reason = remarks or "Loan rejected by admin"
        loan.approved_by = approved_by
        db.commit()
        db.refresh(loan)
        emit_event("LOAN_REJECTED", {"loan_id": loan.id, "customer_id": loan.customer_id})
        logger.info(f"Loan rejected: ID={loan.id}")
        return loan

    # Approve and disburse
    loan.status = LoanStatus.DISBURSED
    loan.approved_by = approved_by
    loan.disbursed_at = datetime.utcnow()
    loan.rejection_reason = None
    db.commit()
    db.refresh(loan)

    # Generate EMI schedule
    generate_emi_schedule(
        db, loan.id, loan.loan_amount, loan.interest_rate,
        loan.tenure_months, loan.emi_amount,
    )

    emit_event("LOAN_APPROVED", {"loan_id": loan.id, "customer_id": loan.customer_id})
    emit_event("LOAN_DISBURSED", {"loan_id": loan.id, "amount": loan.loan_amount})

    logger.info(f"Loan approved and disbursed: ID={loan.id}, Amount=₹{loan.loan_amount}")
    return loan


def get_pending_loans(db: Session):
    """Get all pending loan applications for admin review."""
    return db.query(Loan).filter(Loan.status == LoanStatus.PENDING).order_by(Loan.created_at.desc()).all()


def get_all_loans(db: Session):
    """Get all loans for admin view."""
    return db.query(Loan).order_by(Loan.created_at.desc()).all()


def get_loan_by_id(db: Session, loan_id: int):
    """Get loan with its EMI schedule."""
    loan = db.query(Loan).filter(Loan.id == loan_id).first()
    if not loan:
        raise ValueError(f"Loan with ID {loan_id} not found")
    emi_schedule = db.query(EMISchedule).filter(EMISchedule.loan_id == loan_id).order_by(EMISchedule.emi_number).all()
    return {"loan": loan, "emi_schedule": emi_schedule}


def get_loans_by_customer(db: Session, customer_id: int):
    """Get all loans for a customer."""
    return db.query(Loan).filter(Loan.customer_id == customer_id).order_by(Loan.created_at.desc()).all()
