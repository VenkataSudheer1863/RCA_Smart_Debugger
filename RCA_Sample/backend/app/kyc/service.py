"""
KYC service for customer identity verification.
Two-step flow:
  1. Customer uploads KYC documents (PAN + Aadhaar PDFs) → status = PENDING
  2. Admin approves or rejects → status = APPROVED / REJECTED
"""

import logging
from datetime import datetime
from sqlalchemy.orm import Session
from app.kyc.models import KYCRecord, KYCStatus
from app.customers.models import Customer
from app.notifications.service import emit_event

logger = logging.getLogger(__name__)


def submit_kyc(db: Session, customer_id: int, pan_file_path: str, aadhaar_file_path: str) -> KYCRecord:
    """Customer submits KYC documents. Status is set to PENDING for admin review."""
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise ValueError(f"Customer with ID {customer_id} not found")

    existing = db.query(KYCRecord).filter(KYCRecord.customer_id == customer_id).first()
    if existing and existing.status == KYCStatus.APPROVED:
        raise ValueError("KYC is already approved for this customer")

    if existing:
        existing.pan_file_path = pan_file_path
        existing.aadhaar_file_path = aadhaar_file_path
        existing.status = KYCStatus.PENDING
        existing.remarks = "KYC documents re-submitted, awaiting admin verification"
        existing.verified_by = None
        existing.verified_at = None
        db.commit()
        db.refresh(existing)
        logger.info(f"KYC re-submitted for customer {customer_id}")
        emit_event("KYC_SUBMITTED", {"customer_id": customer_id})
        return existing

    kyc_record = KYCRecord(
        customer_id=customer_id,
        pan_file_path=pan_file_path,
        aadhaar_file_path=aadhaar_file_path,
        status=KYCStatus.PENDING,
        remarks="KYC documents submitted, awaiting admin verification",
    )
    db.add(kyc_record)
    db.commit()
    db.refresh(kyc_record)
    logger.info(f"KYC submitted for customer {customer_id}")
    emit_event("KYC_SUBMITTED", {"customer_id": customer_id})
    return kyc_record


def approve_kyc(db: Session, customer_id: int, approved: bool, remarks: str = None, verified_by: int = None) -> KYCRecord:
    """Admin approves or rejects a KYC submission."""
    record = db.query(KYCRecord).filter(KYCRecord.customer_id == customer_id).first()
    if not record:
        raise ValueError(f"KYC record not found for customer {customer_id}")

    if record.status != KYCStatus.PENDING:
        raise ValueError(f"KYC is not in PENDING state (current: {record.status.value})")

    record.status = KYCStatus.APPROVED if approved else KYCStatus.REJECTED
    record.remarks = remarks or ("KYC approved by admin" if approved else "KYC rejected by admin")
    record.verified_by = verified_by
    record.verified_at = datetime.utcnow()
    db.commit()
    db.refresh(record)
    logger.info(f"KYC {'approved' if approved else 'rejected'} for customer {customer_id}")

    if approved:
        emit_event("KYC_APPROVED", {"customer_id": customer_id})
    else:
        emit_event("KYC_REJECTED", {"customer_id": customer_id})
    return record


def get_kyc_by_customer(db: Session, customer_id: int) -> KYCRecord:
    """Get KYC record for a customer."""
    record = db.query(KYCRecord).filter(KYCRecord.customer_id == customer_id).first()
    if not record:
        raise ValueError(f"KYC record not found for customer {customer_id}")
    return record


def get_all_kyc_records(db: Session):
    """Get all KYC records for admin review."""
    return db.query(KYCRecord).order_by(KYCRecord.created_at.desc()).all()
