"""Analyzes imported requests in the background and saves the results."""

import logging
from collections.abc import Callable
from contextlib import AbstractContextManager
from threading import Event, Lock, Thread

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models import AIAnalysis, CustomerRequest, Import, User
from app.models.enums import AnalysisStatus, ConfidenceLevel, Priority, ReviewStatus
from app.schemas.analysis import AnalysisJob, AnalysisOverview, Classification
from app.schemas.audit import EntityType
from app.services import audit, learning
from app.services.bin import live_request
from app.services.gemini import AIResult, AIServiceError, Classifier
from app.services.requests import lock_request

logger = logging.getLogger(__name__)

BATCH_SIZE = 10

SessionFactory = Callable[[], AbstractContextManager[Session]]


class AlreadyRunning(Exception):
    pass


class NoValidAnswer(Exception):
    pass


class AnalysisRunner:
    """Runs one analysis at a time in a background thread.

    Progress is kept in memory, which is enough for a single backend process. Results are saved
    after every batch, so stopping or restarting loses nothing that was finished.
    """

    def __init__(self) -> None:
        self._lock = Lock()
        self._stop = Event()
        self._job: AnalysisJob | None = None

    @property
    def job(self) -> AnalysisJob | None:
        with self._lock:
            return self._job.model_copy() if self._job else None

    def start(
        self, session_factory: SessionFactory, classifier: Classifier, request_ids: list[int]
    ) -> None:
        with self._lock:
            if self._job and self._job.running:
                raise AlreadyRunning
            self._stop.clear()
            self._job = AnalysisJob(running=True, total=len(request_ids))
        self._launch(lambda: self._run(session_factory, classifier, request_ids))

    def stop(self) -> None:
        """Ask the run to end after the batch in progress."""
        self._stop.set()

    def _launch(self, work: Callable[[], None]) -> None:
        Thread(target=work, name="analysis", daemon=True).start()

    def _run(
        self, session_factory: SessionFactory, classifier: Classifier, request_ids: list[int]
    ) -> None:
        message = None
        try:
            for start in range(0, len(request_ids), BATCH_SIZE):
                if self._stop.is_set():
                    message = "Stopped. Finished results were saved."
                    break
                with session_factory() as session:
                    completed, failed = analyze_batch(
                        session, classifier, request_ids[start : start + BATCH_SIZE]
                    )
                with self._lock:
                    self._job.completed += completed
                    self._job.failed += failed
        except AIServiceError as error:
            message = str(error)
        except Exception:
            logger.exception("Analysis stopped unexpectedly")
            message = "The analysis stopped because of an unexpected error. See the backend log."
        finally:
            with self._lock:
                self._job.running = False
                self._job.message = message


def analyze_batch(
    session: Session, classifier: Classifier, request_ids: list[int]
) -> tuple[int, int]:
    """Analyze and save a few requests. Returns how many were completed and how many failed."""
    requests = session.scalars(
        select(CustomerRequest)
        .join(Import)
        # Skip what was deleted since the run started.
        .where(CustomerRequest.id.in_(request_ids), live_request)
        .order_by(CustomerRequest.id)
    ).all()

    # Identical messages get the same result, so each text is sent only once.
    messages = {request.content_hash: request.customer_message for request in requests}
    results = _find_saved_results(session, classifier.model, list(messages))
    # Every request in a run belongs to the same person.
    examples = learning.get_examples(session, requests[0].import_.user_id) if requests else []
    # Don't keep a database transaction open while waiting for the AI.
    session.commit()

    missing = [key for key in messages if key not in results]
    if missing:
        answers = classifier.classify([messages[key] for key in missing], examples)
        results |= {key: answer for key, answer in zip(missing, answers, strict=True) if answer}
    # One message can spoil a whole answer, so whatever is left is retried on its own.
    if len(missing) > 1:
        for key in missing:
            if key in results:
                continue
            if answer := classifier.classify([messages[key]], examples)[0]:
                results[key] = answer

    completed = 0
    for request in requests:
        result = results.get(request.content_hash)
        if result is None:
            request.analysis_status = AnalysisStatus.FAILED
            continue
        _save_result(session, request, classifier.model, result)
        completed += 1
    session.commit()
    return completed, len(requests) - completed


def analyze_again(
    session: Session, user: User, classifier: Classifier, request_id: int
) -> CustomerRequest | None:
    """Ask the AI about one request now, even if it has a result. Earlier results are kept.

    Returns None if there is no such request. Raises NoValidAnswer if the AI's answer can't
    be used; nothing changes then.
    """
    user_id = user.id
    message = session.scalar(
        select(CustomerRequest.customer_message)
        .join(Import)
        .where(CustomerRequest.id == request_id, Import.user_id == user_id, live_request)
    )
    examples = learning.get_examples(session, user_id, without_request=request_id)
    # Don't keep a database transaction open while waiting for the AI.
    session.commit()
    if message is None:
        return None
    result = classifier.classify([message], examples)[0]
    if result is None:
        raise NoValidAnswer

    request = lock_request(session, user, request_id)
    if request is None:
        return None
    old = {"category": request.category, "priority": request.priority}
    for field in _find_replaceable_fields(session, request):
        setattr(request, field, None)
    _save_result(session, request, classifier.model, result)
    audit.record(
        session,
        user_id,
        EntityType.REQUEST,
        request_id,
        "analyzed_again",
        old=old,
        new={"category": request.category, "priority": request.priority},
    )
    session.commit()
    return request


def _find_replaceable_fields(session: Session, request: CustomerRequest) -> set[str]:
    """Which of category and priority came from the AI and were never confirmed by a person."""
    reviews = set(
        session.scalars(select(AIAnalysis.review_status).where(AIAnalysis.request_id == request.id))
    )
    if not reviews or reviews & {ReviewStatus.ACCEPTED, ReviewStatus.MODIFIED}:
        return set()
    return {
        field for field in ("category", "priority") if not getattr(request, f"{field}_confirmed")
    }


def select_request_ids(session: Session, user: User, limit: int | None) -> list[int]:
    """Requests still to analyze: new ones first, then earlier failures."""
    return list(
        session.scalars(
            select(CustomerRequest.id)
            .join(Import)
            .where(
                Import.user_id == user.id,
                live_request,
                CustomerRequest.analysis_status != AnalysisStatus.COMPLETED,
            )
            .order_by(CustomerRequest.analysis_status == AnalysisStatus.FAILED, CustomerRequest.id)
            .limit(limit)
        )
    )


def get_overview(
    session: Session, user: User, settings: Settings, job: AnalysisJob | None
) -> AnalysisOverview:
    rows = session.execute(
        select(CustomerRequest.analysis_status, func.count())
        .join(Import)
        .where(Import.user_id == user.id, live_request)
        .group_by(CustomerRequest.analysis_status)
    )
    counts = {status: count for status, count in rows}
    return AnalysisOverview(
        configured=settings.gemini_configured,
        model=settings.gemini_model,
        pending=counts.get(AnalysisStatus.PENDING, 0),
        completed=counts.get(AnalysisStatus.COMPLETED, 0),
        failed=counts.get(AnalysisStatus.FAILED, 0),
        job=job,
    )


def _find_saved_results(session: Session, model: str, hashes: list[str]) -> dict[str, AIResult]:
    """Results for the same messages, except where a person disagreed with the latest one."""
    rows = session.execute(
        select(
            CustomerRequest.content_hash,
            AIAnalysis.raw_response,
            AIAnalysis.example_count,
            AIAnalysis.review_status,
        )
        .join(AIAnalysis)
        .where(CustomerRequest.content_hash.in_(hashes), AIAnalysis.model_name == model)
        .order_by(AIAnalysis.id)
    )
    results = {}
    for key, raw, example_count, review_status in rows:
        if review_status in (ReviewStatus.MODIFIED, ReviewStatus.REJECTED):
            results.pop(key, None)
            continue
        try:
            results[key] = AIResult(Classification.model_validate(raw), raw, example_count)
        except ValidationError:
            # Saved under older rules, so it needs a fresh analysis.
            continue
    return results


def _save_result(session: Session, request: CustomerRequest, model: str, result: AIResult) -> None:
    classification = result.classification
    values = classification.model_dump()
    # Don't rely on the AI alone to ask for a person's attention.
    values["requires_human_review"] |= (
        classification.priority == Priority.CRITICAL
        or classification.confidence_level == ConfidenceLevel.LOW
    )
    session.add(
        AIAnalysis(
            request_id=request.id,
            model_name=model,
            raw_response=result.raw,
            example_count=result.example_count,
            **values,
        )
    )
    request.analysis_status = AnalysisStatus.COMPLETED
    # Keep anything a person has already set.
    request.category = request.category or classification.category
    request.priority = request.priority or classification.priority


runner = AnalysisRunner()
