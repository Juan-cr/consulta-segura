"""Model fallback, checked with a simulated Gemini (no key or network needed)."""
from types import SimpleNamespace

import pytest

from consulta_segura import interpreter
from consulta_segura.interpreter import GeminiInterpreter
from consulta_segura.validator import RejectedQuery

OK = SimpleNamespace(text='{"soportada": true}')


class ApiError(Exception):
    def __init__(self, code, text=""):
        super().__init__(text)
        self.code = code


MINUTE = ApiError(429, "GenerateRequestsPerMinutePerProjectPerModel-FreeTier 'retryDelay': '20s'")
DAY = ApiError(429, "GenerateRequestsPerDayPerProjectPerModel-FreeTier 'retryDelay': '20s'")


@pytest.fixture
def build(monkeypatch):
    waits = []
    monkeypatch.setattr(interpreter.time, "sleep", waits.append)

    def _build(replies: dict):
        calls = []

        def generate(model, contents, config):
            calls.append(model)
            reply = replies[model].pop(0) if len(replies[model]) > 1 else replies[model][0]
            if isinstance(reply, Exception):
                raise reply
            return reply

        gemini = GeminiInterpreter("fake-key", models=tuple(replies))
        gemini._client = SimpleNamespace(models=SimpleNamespace(generate_content=generate))
        return gemini, calls, waits
    return _build


def test_moves_past_retired_and_exhausted_models_and_remembers_them(build):
    gemini, calls, waits = build({"a": [ApiError(404)], "b": [DAY], "c": [OK]})
    gemini("x")
    gemini("x")
    assert calls == ["a", "b", "c", "c"] and waits == []


def test_waits_as_long_as_google_asks(build):
    gemini, calls, waits = build({"a": [MINUTE, OK]})
    assert gemini("x") == {"soportada": True}
    assert waits == [21]


@pytest.mark.parametrize("error,message", [(MINUTE, "por minuto"), (DAY, "cuota diaria"), (ApiError(503), "no está respondiendo"),
                                           (ApiError(404), "Ningún modelo")])
def test_each_failure_has_its_own_message_and_a_wait_limit(build, error, message):
    gemini, _calls, waits = build({"a": [error]})
    with pytest.raises(RejectedQuery, match=message):
        gemini("x")
    assert sum(waits) <= interpreter.MAX_WAIT


def test_a_bad_key_is_not_reported_as_quota(build):
    gemini, _calls, _waits = build({"a": [ApiError(400, "API key not valid")]})
    with pytest.raises(ApiError):
        gemini("x")
