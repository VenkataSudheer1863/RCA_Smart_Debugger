"""
Payment service for processing loan EMI payments.
"""

import logging
import uuid
from datetime import datetime
from sqlalchemy.orm import Session

from app.payments.models import Payment, PaymentStatus
from app.payments.schemas import PaymentProcessRequest
from app.loans.models import Loan, EMISchedule, LoanStatus
from app.notifications.service import emit_event

logger = logging.getLogger(__name__)

LATE_FEE_AMOUNT = 500.0  # Fixed late fee for failed/overdue payments


def process_payment(db: Session, loan_id: int, payment_data: PaymentProcessRequest) -> Payment:
    """Process an EMI payment for a loan."""
    # Verify loan exists and is active
    loan = db.query(Loan).filter(Loan.id == loan_id).first()
    if not loan:
        raise ValueError(f"Loan with ID {loan_id} not found")
    if loan.status not in [LoanStatus.DISBURSED, LoanStatus.APPROVED]:
        raise ValueError(f"Loan is not active. Current status: {loan.status.value}")

    # Get EMI schedule entry
    emi = db.query(EMISchedule).filter(
        EMISchedule.loan_id == loan_id,
        EMISchedule.emi_number == payment_data.emi_number,
    ).first()
    if not emi:
        raise ValueError(f"EMI #{payment_data.emi_number} not found for loan {loan_id}")
    if emi.status == "PAID":
        raise ValueError(f"EMI #{payment_data.emi_number} is already paid")

    payment_amount = payment_data.amount or emi.emi_amount
    transaction_ref = f"TXN-{uuid.uuid4().hex[:12].upper()}"

    # Simulate payment failure if requested
    if payment_data.simulate_failure:
        late_fee = LATE_FEE_AMOUNT
        total_amount = payment_amount + late_fee
        payment = Payment(
            loan_id=loan_id,
            emi_number=payment_data.emi_number,
            amount=payment_amount,
            late_fee=late_fee,
            total_amount=total_amount,
            status=PaymentStatus.FAILED,
            payment_method=payment_data.payment_method,
            transaction_ref=transaction_ref,
            remarks=f"Payment failed. Late fee of ₹{late_fee} applied.",
        )
        emi.status = "OVERDUE"
        db.add(payment)
        db.commit()
        db.refresh(payment)

        emit_event("PAYMENT_FAILED", {"loan_id": loan_id, "emi_number": payment_data.emi_number})
        logger.warning(f"Payment failed for loan {loan_id}, EMI #{payment_data.emi_number}")
        return payment

    # Successful payment
    payment = Payment(
        loan_id=loan_id,
        emi_number=payment_data.emi_number,
        amount=payment_amount,
        late_fee=0.0,
        total_amount=payment_amount,
        status=PaymentStatus.SUCCESS,
        payment_method=payment_data.payment_method,
        transaction_ref=transaction_ref,
        remarks="Payment successful",
        paid_at=datetime.utcnow(),
    )
    emi.status = "PAID"
    emi.paid_at = datetime.utcnow()

    db.add(payment)
    db.commit()
    db.refresh(payment)

    # Check if all EMIs are paid → close loan
    pending_emis = db.query(EMISchedule).filter(
        EMISchedule.loan_id == loan_id,
        EMISchedule.status != "PAID",
    ).count()
    if pending_emis == 0:
        loan.status = LoanStatus.CLOSED
        db.commit()
        logger.info(f"Loan {loan_id} fully paid and closed")

    emit_event("PAYMENT_SUCCESS", {"loan_id": loan_id, "emi_number": payment_data.emi_number})
    logger.info(f"Payment processed for loan {loan_id}, EMI #{payment_data.emi_number}")
    return payment


def get_payments_by_loan(db: Session, loan_id: int):
    """Get all payments for a loan."""
    return db.query(Payment).filter(Payment.loan_id == loan_id).order_by(Payment.emi_number).all()


def get_payments_by_customer(db: Session, customer_id: int):
    """Get all payments for all loans belonging to a customer."""
    from app.loans.models import Loan
    loan_ids = [l.id for l in db.query(Loan).filter(Loan.customer_id == customer_id).all()]
    if not loan_ids:
        return []
    return db.query(Payment).filter(Payment.loan_id.in_(loan_ids)).order_by(Payment.paid_at.desc()).all()
