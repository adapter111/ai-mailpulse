import json

import pytest
from google.genai.errors import ClientError, ServerError

from app.core.config import Settings
from app.services.gemini import AIServiceError, GeminiClient, parse_results

VALID = {
    "category": "delivery",
    "priority": "high",
    "sentiment": "negative",
    "summary": "Parcel is late",
    "suggested_action": "Contact the courier",
    "requires_human_review": False,
    "confidence_level": "high",
    "reasoning": "The customer reports a late parcel",
    "language": "en",
    "translation": None,
}


def answer(*items: dict) -> str:
    return json.dumps({"results": list(items)})


def test_results_are_matched_by_id():
    text = answer({"id": 2, **VALID, "summary": "Second"}, {"id": 1, **VALID, "summary": "First"})
    results = parse_results(text, 2)
    assert [result.classification.summary for result in results] == ["First", "Second"]
    assert results[0].raw == {**VALID, "summary": "First"}


@pytest.mark.parametrize(
    "bad",
    [
        {**VALID, "category": "spam"},
        {**VALID, "summary": "   "},
        {key: value for key, value in VALID.items() if key != "reasoning"},
    ],
)
def test_one_invalid_result_does_not_discard_the_rest(bad: dict):
    results = parse_results(answer({"id": 1, **bad}, {"id": 2, **VALID}), 2)
    assert results[0] is None
    assert results[1] is not None


def test_conflicting_and_unknown_ids_are_ignored():
    text = answer({"id": 1, **VALID}, {"id": 1, **VALID}, {"id": 1, **VALID}, {"id": 9, **VALID})
    assert parse_results(text, 2) == [None, None]


@pytest.mark.parametrize("text", [None, "", "not json", "[]", "{}", '{"results": 5}'])
def test_unreadable_answers(text: str | None):
    assert parse_results(text, 2) == [None, None]


@pytest.mark.parametrize(
    ("error", "explanation"),
    [
        (ClientError(429, {"error": {"message": "quota"}}), "usage limit"),
        (ClientError(400, {"error": {"message": "API key not valid."}}), "refused the API key"),
        (ClientError(403, {"error": {"message": "denied"}}), "refused the API key"),
        (ClientError(404, {"error": {"message": "no model"}}), "GEMINI_MODEL"),
        (ServerError(503, {"error": {"message": "busy"}}), "temporarily unavailable"),
        (ConnectionError("offline"), "couldn't be reached"),
    ],
)
def test_failures_are_explained(monkeypatch, error: Exception, explanation: str):
    classifier = GeminiClient(Settings(_env_file=None, gemini_api_key="test"))

    def fail(**_):
        raise error

    monkeypatch.setattr(classifier._client.models, "generate_content", fail)
    with pytest.raises(AIServiceError, match=explanation):
        classifier.classify(["Hello"])


@pytest.mark.parametrize(
    ("returned", "language"),
    [("pl", "pl"), (" PT-br ", "pt"), ("Polish", "und"), ("", "und"), (None, "und"), (7, "und")],
)
def test_unusual_language_codes_do_not_lose_the_result(returned, language: str):
    (result,) = parse_results(answer({"id": 1, **VALID, "language": returned}), 1)
    assert result.classification.language == language


@pytest.mark.parametrize(
    ("language", "returned", "kept"),
    [("pl", " Hello ", "Hello"), ("pl", "  ", None), ("pl", None, None), ("en", "Hello", None)],
)
def test_translation_is_kept_only_when_useful(language: str, returned, kept):
    item = {"id": 1, **VALID, "language": language, "translation": returned}
    (result,) = parse_results(answer(item), 1)
    assert result.classification.translation == kept
