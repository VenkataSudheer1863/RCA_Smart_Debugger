"""
Reporting service for generating monthly and portfolio reports.
"""

import logging
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.loans.models import Loan, LoanStatus, EMISchedule
from app.payments.models import Payment, PaymentStatus
from app.customers.models import Customer
from app.credit.models import CreditScore

logger = logging.getLogger(__name__)


def generate_monthly_report(db: Session):
    """Generate a monthly summary report."""
    current_period = datetime.utcnow().strftime("%Y-%m")

    total_loans = db.query(Loan).count()
    disbursed = db.query(Loan).filter(Loan.status.in_([LoanStatus.DISBURSED, LoanStatus.CLOSED])).all()
    total_disbursed_amount = sum(l.loan_amount for l in disbursed)
    active = db.query(Loan).filter(Loan.status == LoanStatus.DISBURSED).count()
    closed = db.query(Loan).filter(Loan.status == LoanStatus.CLOSED).count()
    rejected = db.query(Loan).filter(Loan.status == LoanStatus.REJECTED).count()
    defaults = db.query(Loan).filter(Loan.status == LoanStatus.DEFAULT).count()

    successful_payments = db.query(func.sum(Payment.amount)).filter(
        Payment.status == PaymentStatus.SUCCESS
    ).scalar() or 0.0

    avg_amount = total_disbursed_amount / len(disbursed) if disbursed else 0.0

    return {
        "report_period": current_period,
        "total_loans_issued": total_loans,
        "total_amount_disbursed": round(total_disbursed_amount, 2),
        "total_collections": round(successful_payments, 2),
        "active_loans": active,
        "closed_loans": closed,
        "rejected_loans": rejected,
        "default_loans": defaults,
        "average_loan_amount": round(avg_amount, 2),
        "generated_at": datetime.utcnow(),
    }


def generate_portfolio_report(db: Session):
    """Generate a portfolio overview report."""
    total_customers = db.query(Customer).count()
    total_loans = db.query(Loan).count()

    disbursed_loans = db.query(Loan).filter(
        Loan.status.in_([LoanStatus.DISBURSED, LoanStatus.CLOSED])
    ).all()
    total_disbursed = sum(l.loan_amount for l in disbursed_loans)

    # Calculate outstanding
    active_loans = db.query(Loan).filter(Loan.status == LoanStatus.DISBURSED).all()
    total_outstanding = 0.0
    for loan in active_loans:
        pending_emis = db.query(EMISchedule).filter(
            EMISchedule.loan_id == loan.id,
            EMISchedule.status != "PAID",
        ).all()
        total_outstanding += sum(e.outstanding_balance for e in pending_emis[:1])  # First pending EMI balance

    total_collections = db.query(func.sum(Payment.amount)).filter(
        Payment.status == PaymentStatus.SUCCESS
    ).scalar() or 0.0

    active_count = len(active_loans)
    closed_count = db.query(Loan).filter(Loan.status == LoanStatus.CLOSED).count()

    # NPA: loans with 3+ overdue EMIs
    npa_count = 0
    npa_amount = 0.0
    for loan in active_loans:
        overdue = db.query(EMISchedule).filter(
            EMISchedule.loan_id == loan.id,
            EMISchedule.status == "OVERDUE",
        ).count()
        if overdue >= 3:
            npa_count += 1
            npa_amount += loan.loan_amount

    avg_score = db.query(func.avg(CreditScore.score)).scalar() or 0.0

    # Loan status breakdown
    status_counts = {}
    for status in LoanStatus:
        count = db.query(Loan).filter(Loan.status == status).count()
        if count > 0:
            status_counts[status.value] = count

    return {
        "total_customers": total_customers,
        "total_loans": total_loans,
        "total_disbursed": round(total_disbursed, 2),
        "total_outstanding": round(total_outstanding, 2),
        "total_collections": round(total_collections, 2),
        "active_loans": active_count,
        "closed_loans": closed_count,
        "npa_count": npa_count,
        "npa_amount": round(npa_amount, 2),
        "average_credit_score": round(avg_score, 2),
        "loan_by_status": status_counts,
        "generated_at": datetime.utcnow(),
    }
