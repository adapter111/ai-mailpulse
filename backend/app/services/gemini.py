"""The only module that talks to Google Gemini."""

import json
import logging
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import BaseModel, ValidationError

from app.core.config import Settings
from app.schemas.analysis import Classification
from app.schemas.reports import ReportDraft
from app.services.learning import Example
from app.services.prompts import CLASSIFICATION_PROMPT, CORRECTIONS_PROMPT, REPORT_PROMPT

logger = logging.getLogger(__name__)

# Room for ten translated messages.
MAX_OUTPUT_TOKENS = 32_768
TIMEOUT_MS = 60_000
REPORT_ATTEMPTS = 2


class AIServiceError(Exception):
    """Gemini can't be used right now. The message is shown to the user."""


@dataclass(frozen=True)
class AIResult:
    classification: Classification
    # What the AI returned for this message, before validation.
    raw: dict[str, Any]
    # How many corrections it got as examples.
    example_count: int = 0


class Classifier(Protocol):
    model: str

    def classify(
        self, messages: list[str], examples: Sequence[Example] = ()
    ) -> list[AIResult | None]:
        """One result per message, in order. None where the AI gave no valid answer."""
        ...


class ReportWriter(Protocol):
    model: str

    def write_report(self, facts: str) -> ReportDraft: ...


class _Item(Classification):
    id: int


class _Response(BaseModel):
    results: list[_Item]


class GeminiClient:
    def __init__(self, settings: Settings) -> None:
        self.model = settings.gemini_model
        self._seconds_between_calls = 60 / settings.gemini_requests_per_minute
        self._next_call = 0.0
        self._client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=types.HttpOptions(
                timeout=TIMEOUT_MS,
                # Waits about 2, 4 and 8 seconds after rate limits and temporary errors.
                retry_options=types.HttpRetryOptions(attempts=4, initial_delay=2, max_delay=30),
            ),
        )

    def classify(
        self, messages: list[str], examples: Sequence[Example] = ()
    ) -> list[AIResult | None]:
        prompt = [
            json.dumps(
                [{"id": number, "text": text} for number, text in enumerate(messages, start=1)],
                ensure_ascii=False,
            )
        ]
        instructions = CLASSIFICATION_PROMPT
        if examples:
            prompt.insert(0, _describe_corrections(examples))
            instructions += CORRECTIONS_PROMPT
        return parse_results(
            self._generate(prompt, instructions, _Response), len(messages), len(examples)
        )

    def write_report(self, facts: str) -> ReportDraft:
        for _ in range(REPORT_ATTEMPTS):
            try:
                return ReportDraft.model_validate_json(
                    self._generate([facts], REPORT_PROMPT, ReportDraft) or ""
                )
            except ValidationError as error:
                logger.warning("Rejected a Gemini report: %s problem(s)", error.error_count())
        raise AIServiceError("Gemini didn't return a usable report. Try again.")

    def _generate(
        self, prompt: list[str], instructions: str, schema: type[BaseModel]
    ) -> str | None:
        time.sleep(max(0.0, self._next_call - time.monotonic()))
        self._next_call = time.monotonic() + self._seconds_between_calls
        try:
            response = self._client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=instructions,
                    response_mime_type="application/json",
                    response_json_schema=schema.model_json_schema(),
                    max_output_tokens=MAX_OUTPUT_TOKENS,
                ),
            )
        except APIError as error:
            logger.error("Gemini returned %s %s: %s", error.code, error.status, error.message)
            raise AIServiceError(_explain(error)) from error
        except Exception as error:
            logger.exception("Gemini request failed")
            raise AIServiceError(
                "Gemini couldn't be reached. Check your internet connection."
            ) from error
        return response.text


def _describe_corrections(examples: Sequence[Example]) -> str:
    return json.dumps(
        [
            {
                "text": example.message,
                "yours": {"category": example.ai_category, "priority": example.ai_priority},
                "correct": {"category": example.category, "priority": example.priority},
            }
            for example in examples
        ],
        ensure_ascii=False,
    )


def parse_results(text: str | None, count: int, example_count: int = 0) -> list[AIResult | None]:
    """Validate each result separately, so one bad answer doesn't discard the rest."""
    results: list[AIResult | None] = [None] * count
    try:
        items = json.loads(text or "")["results"]
    except ValueError, KeyError, TypeError:
        logger.warning("Gemini returned no readable results")
        return results
    if not isinstance(items, list):
        return results

    seen: set[int] = set()
    for item in items:
        try:
            number = _Item.model_validate(item).id
        except ValidationError as error:
            logger.warning("Rejected a Gemini result: %s problem(s)", error.error_count())
            continue
        if not 1 <= number <= count:
            continue
        if number in seen:
            # Two answers for one message: neither can be trusted.
            results[number - 1] = None
            continue
        seen.add(number)
        raw = {key: value for key, value in item.items() if key != "id"}
        results[number - 1] = AIResult(Classification.model_validate(raw), raw, example_count)
    return results


def _explain(error: APIError) -> str:
    if error.code == 429:
        return "The Gemini usage limit was reached. Wait a while, then continue."
    if error.code in (401, 403) or "api key" in (error.message or "").lower():
        return "Gemini refused the API key. Check GEMINI_API_KEY in .env, then restart the backend."
    if error.code == 404:
        return "The Gemini model wasn't found. Check GEMINI_MODEL in .env."
    if error.code >= 500:
        return "Gemini is temporarily unavailable. Try again in a few minutes."
    return f"Gemini rejected the request (error {error.code}). See the backend log for details."
