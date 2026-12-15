"""The LLM path is exercised with a simulated HTTP endpoint: no network, no API key needed."""
import json

import httpx
import pytest

from app.config import settings
from app.services import recommender
from app.services.cv_parser import parse_cv
from app.services.job_parser import parse_job
from app.services.matcher import match

from .conftest import SAMPLES

LLM_OUTPUT = {
    "summary": "Strong data-analysis base; deep learning is the main gap.",
    "recommendations": [
        {"type": "cv", "priority": "low", "text": "Add a summary."},
        {"type": "skill", "priority": "high", "text": "Learn PyTorch with a small CNN project."},
    ],
    "roadmap": [{"title": "Phase 1", "timeframe": "Weeks 1-3", "items": ["Study PyTorch"]}],
}


def completion(content, finish_reason="stop", refusal=None):
    message = {"role": "assistant", "content": content, "refusal": refusal}
    return httpx.Response(200, json={"choices": [{"message": message, "finish_reason": finish_reason}]})


def install_fake(monkeypatch, behaviour):
    """Route httpx.post to ``behaviour(url, headers, payload)`` and configure the LLM settings."""
    calls = []

    def fake_post(url, headers=None, json=None, timeout=None):
        calls.append({"url": url, "headers": headers, "payload": json})
        response = behaviour(url, headers, json)
        response.request = httpx.Request("POST", url)
        return response

    monkeypatch.setattr(recommender.httpx, "post", fake_post)
    monkeypatch.setattr(settings, "llm_base_url", "https://llm.example.test/v1/")
    monkeypatch.setattr(settings, "llm_api_key", "test-key")
    monkeypatch.setattr(settings, "llm_model", "test-model")
    monkeypatch.setattr(settings, "llm_enabled", True)
    return calls


@pytest.fixture
def inputs():
    cvt, jt = (SAMPLES / "cv_tr_ayse.txt").read_text(), (SAMPLES / "job_tr_data_intern.txt").read_text()
    cv, job = parse_cv(cvt), parse_job(jt)
    return cvt, jt, cv, job, match(cv, cvt, job, jt, "tr")


def test_llm_output_is_used_and_sorted(monkeypatch, inputs):
    calls = install_fake(monkeypatch, lambda *_: completion(json.dumps(LLM_OUTPUT)))
    advice, source = recommender.recommend(*inputs, lang="tr", use_llm=True)
    assert source == "llm"
    assert advice["summary"].startswith("Strong")
    assert advice["recommendations"][0]["priority"] == "high"

    call = calls[0]
    assert call["url"] == "https://llm.example.test/v1/chat/completions"
    assert call["headers"]["Authorization"] == "Bearer test-key"
    payload = call["payload"]
    assert payload["model"] == "test-model"
    assert payload["response_format"]["type"] == "json_schema"
    assert payload["response_format"]["json_schema"]["schema"] == recommender.LLM_SCHEMA
    assert "Turkish" in payload["messages"][0]["content"]
    assert inputs[0] in payload["messages"][1]["content"]   # the full CV text is sent, not truncated


@pytest.mark.parametrize("behaviour", [
    lambda *_: completion(None, refusal="I can't help with that."),
    lambda *_: completion(json.dumps(LLM_OUTPUT)[:50], finish_reason="length"),
    lambda *_: completion("{not json"),
    lambda *_: completion(json.dumps({"summary": "x"})),  # missing keys
    lambda *_: httpx.Response(200, json={"choices": []}),
    lambda *_: httpx.Response(500, json={"error": "boom"}),
    lambda *_: httpx.Response(401, json={"error": "bad key"}),
])
def test_bad_llm_responses_fall_back_to_rules(monkeypatch, inputs, behaviour):
    install_fake(monkeypatch, behaviour)
    advice, source = recommender.recommend(*inputs, lang="tr", use_llm=True)
    assert source == "rules"
    assert advice["recommendations"]


def test_network_errors_fall_back_to_rules(monkeypatch, inputs):
    def fail(url, *_):
        raise httpx.ConnectError("unreachable", request=httpx.Request("POST", url))

    install_fake(monkeypatch, fail)
    assert recommender.recommend(*inputs, lang="en", use_llm=True)[1] == "rules"


@pytest.mark.parametrize("missing", ["llm_base_url", "llm_api_key", "llm_model"])
def test_llm_not_called_unless_fully_configured(monkeypatch, inputs, missing):
    calls = install_fake(monkeypatch, lambda *_: completion(json.dumps(LLM_OUTPUT)))
    assert recommender.recommend(*inputs, lang="en", use_llm=False)[1] == "rules"
    monkeypatch.setattr(settings, missing, None)
    assert recommender.recommend(*inputs, lang="en", use_llm=True)[1] == "rules"
    assert calls == []
