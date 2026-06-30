"""
Credit scoring service. Simulates credit score generation.
"""

import logging
import random
import json
from sqlalchemy.orm import Session
from app.credit.models import CreditScore
from app.customers.models import Customer
from app.kyc.models import KYCRecord, KYCStatus
from app.notifications.service import emit_event

logger = logging.getLogger(__name__)

# Credit scoring factors for simulation
CREDIT_FACTORS = [
    "Payment history",
    "Credit utilization ratio",
    "Length of credit history",
    "Credit mix",
    "New credit inquiries",
    "Outstanding debt",
    "Employment stability",
    "Income level",
]


def _classify_risk(score: int) -> str:
    """Classify risk category based on credit score."""
    if score >= 750:
        return "LOW"
    elif score >= 650:
        return "MEDIUM"
    elif score >= 500:
        return "HIGH"
    else:
        return "VERY_HIGH"


def _generate_factors(score: int) -> str:
    """Generate realistic credit factors as JSON string."""
    selected = random.sample(CREDIT_FACTORS, min(4, len(CREDIT_FACTORS)))
    factor_details = []
    for factor in selected:
        impact = "POSITIVE" if score >= 650 else random.choice(["POSITIVE", "NEGATIVE"])
        factor_details.append({"factor": factor, "impact": impact})
    return json.dumps(factor_details)


def generate_credit_score(db: Session, customer_id: int) -> CreditScore:
    """Generate a credit score for a customer. Requires KYC approval."""
    # Check customer exists
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise ValueError(f"Customer with ID {customer_id} not found")

    # Check KYC is approved
    kyc = db.query(KYCRecord).filter(
        KYCRecord.customer_id == customer_id,
        KYCRecord.status == KYCStatus.APPROVED,
    ).first()
    if not kyc:
        raise ValueError("KYC must be APPROVED before generating credit score")

    # Generate score based on income (simulation)
    base_score = 500
    income_factor = min(int(customer.monthly_income / 10000) * 30, 200)
    employment_factor = 50 if customer.employment_type == "SALARIED" else 20
    random_factor = random.randint(-50, 100)
    score = max(300, min(900, base_score + income_factor + employment_factor + random_factor))

    # Check for existing score and update
    existing = db.query(CreditScore).filter(CreditScore.customer_id == customer_id).first()
    if existing:
        existing.score = score
        existing.risk_category = _classify_risk(score)
        existing.factors = _generate_factors(score)
        db.commit()
        db.refresh(existing)
        emit_event("CREDIT_GENERATED", {"customer_id": customer_id, "score": score})
        return existing

    credit_score = CreditScore(
        customer_id=customer_id,
        score=score,
        risk_category=_classify_risk(score),
        factors=_generate_factors(score),
    )
    db.add(credit_score)
    db.commit()
    db.refresh(credit_score)
    logger.info(f"Credit score generated for customer {customer_id}: {score}")

    emit_event("CREDIT_GENERATED", {"customer_id": customer_id, "score": score})
    return credit_score


def get_credit_score(db: Session, customer_id: int) -> CreditScore:
    """Get the latest credit score for a customer."""
    score = db.query(CreditScore).filter(CreditScore.customer_id == customer_id).first()
    if not score:
        raise ValueError(f"Credit score not found for customer {customer_id}")
    return score
