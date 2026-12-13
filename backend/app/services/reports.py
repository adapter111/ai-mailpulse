import json
import re

from sqlalchemy import Row, Select, case, func, select
from sqlalchemy.orm import Session

from app.models import ActionItem, BusinessReport, CustomerRequest, Import, User
from app.models.enums import Priority
from app.schemas.audit import EntityType
from app.schemas.reports import (
    ActionRead,
    DraftAction,
    ReportContent,
    ReportDraft,
    ReportListItem,
    ReportRead,
    ReportStatistics,
)
from app.services import audit
from app.services.bin import live_report
from app.services.dashboard import OPEN_STATUSES, get_breakdown
from app.services.gemini import ReportWriter
from app.services.requests import LatestAnalysis, needs_review, with_latest_analysis
from app.services.trends import get_trends

MAX_EXAMPLES = 25
HISTORY_LIMIT = 50


class NothingToReport(Exception):
    pass


def create_report(
    session: Session, user: User, writer: ReportWriter, import_id: int
) -> ReportRead | None:
    """Write a report about one import. Returns None if there is no such import."""
    filename = session.scalar(
        select(Import.filename).where(
            Import.id == import_id, Import.user_id == user.id, Import.deleted_at.is_(None)
        )
    )
    if filename is None:
        return None
    user_id = user.id
    statistics, trends_complete = _get_statistics(session, user, import_id)
    if not statistics.analyzed_requests:
        raise NothingToReport
    facts = json.dumps(
        {
            "figures": statistics.model_dump(mode="json", exclude={"unverified_numbers"}),
            "categories_compared": trends_complete,
            "examples": _get_examples(session, user, import_id),
        },
        ensure_ascii=False,
    )
    # Don't keep a database transaction open while waiting for the AI.
    session.commit()

    draft = writer.write_report(facts)
    statistics.unverified_numbers = find_unverified_numbers(draft, facts)
    report = BusinessReport(
        import_id=import_id,
        title=f"Customer request report: {filename}"[:255],
        executive_summary=draft.executive_summary,
        report_content=ReportContent(**draft.model_dump()).model_dump(mode="json"),
        statistics=statistics.model_dump(mode="json"),
        actions=[
            ActionItem(
                title=action.title,
                description=action.description,
                priority=action.priority,
                source_data=_get_source(action, statistics),
                suggested_next_step=action.next_step,
            )
            for action in draft.actions
        ],
    )
    session.add(report)
    session.flush()
    audit.record(
        session,
        user_id,
        EntityType.REPORT,
        report.id,
        "report_generated",
        new={"model": writer.model, "import_id": import_id},
    )
    session.commit()
    return get_report(session, user, report.id)


def list_reports(session: Session, user: User) -> list[ReportListItem]:
    rows = session.execute(
        _user_reports(user).order_by(BusinessReport.id.desc()).limit(HISTORY_LIMIT)
    )
    return [ReportListItem(**_summarize(row)) for row in rows]


def get_report(session: Session, user: User, report_id: int) -> ReportRead | None:
    row = session.execute(_user_reports(user).where(BusinessReport.id == report_id)).one_or_none()
    if row is None:
        return None
    report = row.BusinessReport
    return ReportRead(
        **_summarize(row),
        content=ReportContent.model_validate(report.report_content),
        statistics=ReportStatistics.model_validate(report.statistics),
        actions=[ActionRead.model_validate(action) for action in report.actions],
    )


def find_unverified_numbers(draft: ReportDraft, facts: str) -> list[str]:
    """Numbers in the findings that aren't in the facts, so a person can check them.

    Recommendations and actions are skipped: "reply within 2 days" is advice, not a finding.
    """
    known = _numbers(facts)
    findings = [
        draft.executive_summary,
        *(text for problem in draft.key_problems for text in (problem.title, problem.detail)),
        draft.sentiment_overview,
        draft.trend_overview,
        *draft.risks,
    ]
    written = _numbers(" ".join(findings))
    return [text for value, text in written.items() if value not in known]


def _numbers(text: str) -> dict[float, str]:
    matches = re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?", text)
    return {float(match.replace(",", "")): match for match in matches}


def _user_reports(user: User) -> Select:
    return (
        select(BusinessReport, Import.filename)
        .join(Import, BusinessReport.import_id == Import.id)
        .where(Import.user_id == user.id, live_report)
    )


def _summarize(row: Row) -> dict:
    report = row.BusinessReport
    return {
        "id": report.id,
        "title": report.title,
        "filename": row.filename,
        "executive_summary": report.executive_summary,
        "created_at": report.created_at,
    }


def _get_statistics(session: Session, user: User, import_id: int) -> tuple[ReportStatistics, bool]:
    total, analyzed, open_, review, first, last = session.execute(
        with_latest_analysis(
            select(
                func.count(),
                func.count(LatestAnalysis.id),
                func.count().filter(CustomerRequest.status.in_(OPEN_STATUSES)),
                func.count().filter(needs_review),
                func.min(CustomerRequest.submitted_at),
                func.max(CustomerRequest.submitted_at),
            ),
            user,
            import_id,
        )
    ).one()
    breakdown = get_breakdown(session, user, import_id)
    trends = get_trends(session, user, import_id)
    statistics = ReportStatistics(
        total_requests=total,
        analyzed_requests=analyzed,
        open_requests=open_,
        needs_review=review,
        first_date=first.date() if first else None,
        last_date=last.date() if last else None,
        by_category=breakdown.by_category,
        by_priority=breakdown.by_priority,
        by_sentiment=breakdown.by_sentiment,
        period_weeks=trends.period_weeks,
        trends=trends.trends,
    )
    return statistics, trends.analysis_complete


def _get_examples(session: Session, user: User, import_id: int) -> list[dict]:
    """The most urgent requests, newest first within each priority."""
    urgency = case(
        {Priority.CRITICAL: 0, Priority.HIGH: 1, Priority.MEDIUM: 2},
        value=CustomerRequest.priority,
        else_=3,
    )
    rows = session.execute(
        with_latest_analysis(
            select(CustomerRequest.category, CustomerRequest.priority, LatestAnalysis.summary),
            user,
            import_id,
        )
        .where(LatestAnalysis.id.is_not(None))
        .order_by(urgency, CustomerRequest.submitted_at.desc().nulls_last(), CustomerRequest.id)
        .limit(MAX_EXAMPLES)
    )
    return [dict(row._mapping) for row in rows]


def _get_source(action: DraftAction, statistics: ReportStatistics) -> dict:
    """The calculated figures behind an action, looked up rather than taken from the AI."""
    if action.category is None:
        return {}
    share = next(item for item in statistics.by_category if item.value == action.category)
    trend = next(
        (
            item
            for item in statistics.trends
            if item.kind == "category" and item.value == action.category
        ),
        None,
    )
    return {
        **share.model_dump(mode="json", exclude={"value"}),
        "category": action.category.value,
        "trend": trend.model_dump(mode="json") if trend else None,
    }
