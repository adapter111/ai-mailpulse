import logging

from fastapi import APIRouter, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api import (
    actions,
    analysis,
    audit,
    bin,
    imports,
    learning,
    mailbox,
    reports,
    requests,
)
from app.api.dependencies import CurrentUser, SessionDep, SettingsDep
from app.schemas.dashboard import DashboardBreakdown, DashboardSummary
from app.schemas.health import Health
from app.schemas.trends import TrendOverview
from app.services import dashboard, trends

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api")
router.include_router(imports.router)
router.include_router(mailbox.router)
router.include_router(analysis.router)
router.include_router(requests.router)
router.include_router(learning.router)
router.include_router(reports.router)
router.include_router(actions.router)
router.include_router(audit.router)
router.include_router(bin.router)


@router.get("/health", tags=["system"])
def health(session: SessionDep, settings: SettingsDep, response: Response) -> Health:
    try:
        session.execute(text("SELECT 1"))
        database = True
    except SQLAlchemyError:
        logger.exception("Database health check failed")
        database = False
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return Health(
        status="ok" if database else "degraded",
        database=database,
        gemini_configured=settings.gemini_configured,
    )


@router.get("/dashboard/summary", tags=["dashboard"])
def dashboard_summary(session: SessionDep, user: CurrentUser) -> DashboardSummary:
    return dashboard.get_summary(session, user)


@router.get("/dashboard/breakdown", tags=["dashboard"])
def dashboard_breakdown(session: SessionDep, user: CurrentUser) -> DashboardBreakdown:
    """Number of requests by category, priority and sentiment, for the charts."""
    return dashboard.get_breakdown(session, user)


@router.get("/dashboard/trends", tags=["dashboard"])
def dashboard_trends(session: SessionDep, user: CurrentUser) -> TrendOverview:
    """Requests per week, and the changes that are too large to be chance."""
    return trends.get_trends(session, user)
