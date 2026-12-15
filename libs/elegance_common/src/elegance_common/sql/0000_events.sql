-- Transactional outbox: events are written in the same transaction as the
-- state change that caused them, then published by the relay (ADR-0004).
CREATE TABLE IF NOT EXISTS outbox (
    id              bigserial   PRIMARY KEY,
    event_id        uuid        NOT NULL UNIQUE,
    type            text        NOT NULL,
    payload         jsonb       NOT NULL,
    occurred_at     timestamptz NOT NULL,
    attempts        integer     NOT NULL DEFAULT 0,
    next_attempt_at timestamptz NOT NULL DEFAULT now(),
    published_at    timestamptz,
    dead            boolean     NOT NULL DEFAULT false,
    last_error      text
);

CREATE INDEX IF NOT EXISTS outbox_pending
    ON outbox (next_attempt_at, id)
    WHERE published_at IS NULL AND NOT dead;

-- Inbox: one row per (event, consumer) makes every consumer idempotent.
CREATE TABLE IF NOT EXISTS inbox (
    event_id     uuid        NOT NULL,
    consumer     text        NOT NULL,
    processed_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (event_id, consumer)
);
