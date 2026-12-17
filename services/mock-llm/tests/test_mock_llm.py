import time

import pytest
from app import main
from fastapi.testclient import TestClient

client = TestClient(main.app)
BODY = {"model": "gpt-4o-mini", "messages": [{"role": "user", "content": "hello there world"}]}


def test_health() -> None:
    assert client.get("/health").json()["status"] == "ok"


def test_completion_schema_and_usage() -> None:
    r = client.post("/v1/chat/completions", json=BODY)
    assert r.status_code == 200
    data = r.json()
    assert data["object"] == "chat.completion"
    assert data["model"] == "gpt-4o-mini"
    assert data["choices"][0]["message"]["role"] == "assistant"
    u = data["usage"]
    assert u["prompt_tokens"] == 3
    assert u["total_tokens"] == u["prompt_tokens"] + u["completion_tokens"]


@pytest.mark.parametrize("status", [429, 500])
def test_forced_status(status: int) -> None:
    r = client.post("/v1/chat/completions", json=BODY, headers={"X-Mock-Status": str(status)})
    assert r.status_code == status
    assert "error" in r.json()


def test_unforceable_status_ignored() -> None:
    r = client.post("/v1/chat/completions", json=BODY, headers={"X-Mock-Status": "418"})
    assert r.status_code == 200


def test_delay() -> None:
    start = time.perf_counter()
    r = client.post("/v1/chat/completions", json=BODY, headers={"X-Mock-Delay-Ms": "200"})
    assert r.status_code == 200
    assert time.perf_counter() - start >= 0.2


def test_chaos_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(main, "CHAOS_ENABLED", False)
    r = client.post("/v1/chat/completions", json=BODY, headers={"X-Mock-Status": "500"})
    assert r.status_code == 200


def test_invalid_body() -> None:
    r = client.post("/v1/chat/completions", json={"model": "x", "messages": []})
    assert r.status_code == 422
