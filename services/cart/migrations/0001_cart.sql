CREATE TABLE cart (
    id             uuid        PRIMARY KEY,
    created_at     timestamptz NOT NULL DEFAULT now(),
    updated_at     timestamptz NOT NULL DEFAULT now(),
    checked_out_at timestamptz                       -- set when its order is placed; the cart is then frozen
);

CREATE TABLE cart_item (
    cart_id        uuid        NOT NULL REFERENCES cart (id) ON DELETE CASCADE,
    slug           text        NOT NULL,
    size           text        NOT NULL,
    qty            integer     NOT NULL CHECK (qty > 0),
    name           text        NOT NULL,             -- snapshot for display; checkout re-prices from catalog
    unit_price_kes integer     NOT NULL CHECK (unit_price_kes > 0),
    added_at       timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (cart_id, slug, size)
);
