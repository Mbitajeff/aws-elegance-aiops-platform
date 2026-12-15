CREATE TABLE orders (
    id              uuid        PRIMARY KEY,
    ref             text        NOT NULL UNIQUE,      -- EL-7K2QXM, what the shopper quotes
    cart_id         uuid        NOT NULL,
    status          text        NOT NULL CHECK (status IN ('PENDING_PAYMENT','PAID','PAYMENT_FAILED','FULFILLED','CANCELLED')),
    items           jsonb       NOT NULL,             -- priced lines at checkout time
    subtotal_kes    integer     NOT NULL,
    delivery_kes    integer     NOT NULL,
    total_kes       integer     NOT NULL CHECK (total_kes > 0),
    customer_name   text        NOT NULL,
    email_enc       text        NOT NULL,             -- AES-GCM, see elegance_common.pii
    phone_enc       text        NOT NULL,
    address         text        NOT NULL,
    city            text        NOT NULL,
    payment_ref     text,
    failure_reason  text,
    idempotency_key text        UNIQUE,
    created_at      timestamptz NOT NULL DEFAULT now(),
    updated_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX orders_recent ON orders (created_at DESC);

CREATE TABLE order_history (
    id          bigserial   PRIMARY KEY,
    order_id    uuid        NOT NULL REFERENCES orders (id),
    from_status text,
    to_status   text        NOT NULL,
    cause       text        NOT NULL,
    at          timestamptz NOT NULL DEFAULT now()
);
