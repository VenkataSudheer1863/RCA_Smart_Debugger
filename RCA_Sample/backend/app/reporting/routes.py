"""
Reporting API routes.
Restricted to ADMIN and LOAN_OFFICER roles.
"""

import logging
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.engine import get_db
from app.reporting.schemas import MonthlyReportResponse, PortfolioReportResponse
from app.reporting.service import generate_monthly_report, generate_portfolio_report
from app.shared.deps import require_role
from app.auth.models import User, UserRole

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/reports", tags=["Reports"])

_admin_only = require_role(UserRole.ADMIN)


@router.get("/monthly", response_model=MonthlyReportResponse)
def get_monthly_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(_admin_only),
):
    """Generate monthly report. ADMIN or LOAN_OFFICER only."""
    return generate_monthly_report(db)


@router.get("/portfolio", response_model=PortfolioReportResponse)
def get_portfolio_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(_admin_only),
):
    """Generate portfolio report. ADMIN or LOAN_OFFICER only."""
    return generate_portfolio_report(db)
