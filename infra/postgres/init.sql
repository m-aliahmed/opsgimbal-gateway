-- Usage log persisted by the worker. Idempotent so container restarts are safe.
CREATE TABLE IF NOT EXISTS usage_logs (
    id                BIGSERIAL PRIMARY KEY,
    request_id        UUID             NOT NULL UNIQUE,  -- dedupe for at-least-once delivery
    api_key_id        TEXT             NOT NULL,
    model             TEXT             NOT NULL,
    provider          TEXT             NOT NULL,
    prompt_tokens     INTEGER          NOT NULL DEFAULT 0 CHECK (prompt_tokens >= 0),
    completion_tokens INTEGER          NOT NULL DEFAULT 0 CHECK (completion_tokens >= 0),
    latency_ms        INTEGER          NOT NULL DEFAULT 0 CHECK (latency_ms >= 0),
    cache_hit         BOOLEAN          NOT NULL DEFAULT FALSE,
    status_code       SMALLINT         NOT NULL,
    cost_usd          NUMERIC(12, 6)   NOT NULL DEFAULT 0,
    created_at        TIMESTAMPTZ      NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_usage_logs_created_at ON usage_logs (created_at);
CREATE INDEX IF NOT EXISTS idx_usage_logs_provider   ON usage_logs (provider);
