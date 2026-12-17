"""Mock OpenAI-compatible LLM server used for local dev and failover testing."""

import asyncio
import os
import time
import uuid
from typing import Literal

from fastapi import FastAPI, Header
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

MOCK_NAME = os.getenv("MOCK_NAME", "mock-llm")
CHAOS_ENABLED = os.getenv("MOCK_CHAOS_ENABLED", "true").lower() == "true"
MAX_DELAY_MS = 30_000
FORCEABLE_STATUSES = {429, 500}

app = FastAPI(title="mock-llm", version="1.0.0")


class Message(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str


class ChatRequest(BaseModel):
    model: str
    messages: list[Message] = Field(min_length=1)
    max_tokens: int | None = Field(default=None, ge=1)
    temperature: float | None = None


def count_tokens(text: str) -> int:
    """Cheap deterministic token estimate (~1 token per word, min 1 if non-empty)."""
    return len(text.split())


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "name": MOCK_NAME}


@app.post("/v1/chat/completions", response_model=None)
async def chat_completions(
    body: ChatRequest,
    x_mock_delay_ms: str | None = Header(default=None),
    x_mock_status: str | None = Header(default=None),
) -> JSONResponse:
    if CHAOS_ENABLED:
        if x_mock_delay_ms and x_mock_delay_ms.isdigit():
            await asyncio.sleep(min(int(x_mock_delay_ms), MAX_DELAY_MS) / 1000)
        if x_mock_status and x_mock_status.isdigit() and int(x_mock_status) in FORCEABLE_STATUSES:
            status = int(x_mock_status)
            headers = {"Retry-After": "1"} if status == 429 else None
            return JSONResponse(
                status_code=status,
                headers=headers,
                content={
                    "error": {
                        "message": f"{MOCK_NAME}: forced status {status}",
                        "type": "mock_error",
                    }
                },
            )

    prompt_text = " ".join(m.content for m in body.messages)
    prompt_tokens = count_tokens(prompt_text)
    last_user = next((m.content for m in reversed(body.messages) if m.role == "user"), "")
    reply = f"[{MOCK_NAME}] Echo: {last_user}"
    completion_tokens = count_tokens(reply)
    if body.max_tokens is not None:
        completion_tokens = min(completion_tokens, body.max_tokens)
        reply = " ".join(reply.split()[:completion_tokens])

    return JSONResponse(
        content={
            "id": f"chatcmpl-{uuid.uuid4().hex[:24]}",
            "object": "chat.completion",
            "created": int(time.time()),
            "model": body.model,
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": reply},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
            },
            "system_fingerprint": MOCK_NAME,
        }
    )
