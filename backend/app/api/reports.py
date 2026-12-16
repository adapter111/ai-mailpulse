from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Response, status

from app.api.analysis import ClientDep
from app.api.dependencies import CurrentUser, SessionDep
from app.schemas.reports import ExportFormat, ReportCreate, ReportListItem, ReportRead
from app.services import report_export, reports
from app.services.gemini import AIServiceError

router = APIRouter(prefix="/reports", tags=["reports"])

ReportId = Annotated[int, Path(gt=0, le=2**31 - 1)]


def _find(session: SessionDep, user: CurrentUser, report_id: int) -> ReportRead:
    report = reports.get_report(session, user, report_id)
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This report doesn't exist.")
    return report


@router.get("")
def list_reports(session: SessionDep, user: CurrentUser) -> list[ReportListItem]:
    """The latest reports, newest first."""
    return reports.list_reports(session, user)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_report(
    body: ReportCreate, session: SessionDep, user: CurrentUser, client: ClientDep
) -> ReportRead:
    """Write a report about one import, or its `last` newest requests. This calls Gemini once
    and can take a minute."""
    try:
        report = reports.create_report(session, user, client, body.import_id, body.last)
    except reports.NothingToReport:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "None of these requests have been analyzed yet. Start an analysis first.",
        ) from None
    except AIServiceError as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error)) from error
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "This import doesn't exist.")
    return report


@router.get("/{report_id}")
def get_report(report_id: ReportId, session: SessionDep, user: CurrentUser) -> ReportRead:
    return _find(session, user, report_id)


@router.get("/{report_id}/export")
def export_report(
    report_id: ReportId,
    session: SessionDep,
    user: CurrentUser,
    file_format: Annotated[ExportFormat, Query(alias="format")],
) -> Response:
    """Download the report as a Markdown or PDF file."""
    report = _find(session, user, report_id)
    if file_format == "pdf":
        content, media_type = report_export.to_pdf(report), "application/pdf"
    else:
        content, media_type = report_export.to_markdown(report), "text/markdown"
    return Response(
        content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="report-{report_id}.{file_format}"'},
    )
