"""
Internal event simulation service (replaces Kafka).
Logs events and triggers downstream actions.
"""

import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

# In-memory event log for simulation
event_log = []


def emit_event(event_type: str, payload: Dict[str, Any]):
    """
    Simulate event emission. In production, this would publish to Kafka.
    Instead, we log the event and store it in-memory.
    """
    event = {
        "event_type": event_type,
        "payload": payload,
    }
    event_log.append(event)
    logger.info(f"[EVENT] {event_type}: {payload}")

    # Simulate downstream event handlers
    _handle_event(event_type, payload)


def _handle_event(event_type: str, payload: Dict[str, Any]):
    """Handle events internally to simulate event-driven architecture."""
    handlers = {
        "KYC_APPROVED": lambda p: logger.info(f"→ Credit generation now available for customer {p.get('customer_id')}"),
        "CREDIT_GENERATED": lambda p: logger.info(f"→ Loan application now available for customer {p.get('customer_id')}"),
        "LOAN_APPROVED": lambda p: logger.info(f"→ EMI schedule created for loan {p.get('loan_id')}"),
        "LOAN_DISBURSED": lambda p: logger.info(f"→ Disbursement notification sent for loan {p.get('loan_id')}"),
        "PAYMENT_SUCCESS": lambda p: logger.info(f"→ Payment confirmation for EMI #{p.get('emi_number')} on loan {p.get('loan_id')}"),
        "PAYMENT_FAILED": lambda p: logger.info(f"→ Late fee applied for EMI #{p.get('emi_number')} on loan {p.get('loan_id')}"),
        "PAYMENT_OVERDUE": lambda p: logger.info(f"→ Overdue notice sent for loan {p.get('loan_id')}"),
    }
    handler = handlers.get(event_type)
    if handler:
        handler(payload)


def get_event_log():
    """Return the in-memory event log."""
    return event_log
