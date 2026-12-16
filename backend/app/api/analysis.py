from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, SessionDep, SettingsDep
from app.core.database import get_engine
from app.schemas.analysis import AnalysisOverview, AnalysisStart
from app.services import analysis
from app.services.analysis import AlreadyRunning, AnalysisRunner, SessionFactory
from app.services.gemini import Classifier, GeminiClient

router = APIRouter(prefix="/analysis", tags=["analysis"])


def get_runner() -> AnalysisRunner:
    return analysis.runner


def get_session_factory() -> SessionFactory:
    """The background run outlives the HTTP request, so it opens its own sessions."""
    return lambda: Session(get_engine())


def get_optional_client(settings: SettingsDep) -> Classifier | None:
    """The AI, or None if no key is set."""
    return GeminiClient(settings) if settings.gemini_configured else None


def get_client(settings: SettingsDep) -> GeminiClient:
    if not settings.gemini_configured:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "No Gemini key is set. Add GEMINI_API_KEY to .env, then restart the backend.",
        )
    return GeminiClient(settings)


RunnerDep = Annotated[AnalysisRunner, Depends(get_runner)]
ClientDep = Annotated[GeminiClient, Depends(get_client)]


@router.get("")
def get_analysis(
    session: SessionDep, user: CurrentUser, settings: SettingsDep, runner: RunnerDep
) -> AnalysisOverview:
    """How many requests are analyzed, and the progress of the current run."""
    # Read the job first: if it ends in between, the counts already include its last batch.
    job = runner.job
    return analysis.get_overview(session, user, settings, job)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def start_analysis(
    body: AnalysisStart,
    session: SessionDep,
    user: CurrentUser,
    settings: SettingsDep,
    runner: RunnerDep,
    client: ClientDep,
    session_factory: Annotated[SessionFactory, Depends(get_session_factory)],
) -> AnalysisOverview:
    """Start analyzing in the background: new requests first, then earlier failures."""
    request_ids = analysis.select_request_ids(session, user, body.limit)
    if not request_ids:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Every request has already been analyzed."
        )
    try:
        runner.start(session_factory, client, request_ids)
    except AlreadyRunning:
        raise HTTPException(status.HTTP_409_CONFLICT, "An analysis is already running.") from None
    return analysis.get_overview(session, user, settings, runner.job)


@router.post("/stop", status_code=status.HTTP_202_ACCEPTED)
def stop_analysis(
    session: SessionDep, user: CurrentUser, settings: SettingsDep, runner: RunnerDep
) -> AnalysisOverview:
    """Stop after the batch in progress. Finished results are kept."""
    runner.stop()
    return analysis.get_overview(session, user, settings, runner.job)
