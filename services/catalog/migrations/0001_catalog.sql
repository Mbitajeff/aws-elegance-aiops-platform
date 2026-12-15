CREATE TABLE collection (
    slug  text PRIMARY KEY,
    name  text NOT NULL,
    blurb text NOT NULL,
    sort  integer NOT NULL
);

CREATE TABLE product (
    slug           text        PRIMARY KEY,
    name           text        NOT NULL,
    collection     text        NOT NULL REFERENCES collection (slug),
    price_kes      integer     NOT NULL CHECK (price_kes > 0),           -- whole shillings, never floats
    compare_at_kes integer     CHECK (compare_at_kes IS NULL OR compare_at_kes > price_kes),
    colour         text        NOT NULL,
    hex            text        NOT NULL,                                 -- swatch and illustration colour
    art            text        NOT NULL,                                 -- garment illustration key for the storefront
    description    text        NOT NULL,
    details        text[]      NOT NULL DEFAULT '{}',
    badge          text        CHECK (badge IN ('NEW', 'LIMITED')),
    rating         numeric(2,1) NOT NULL DEFAULT 0 CHECK (rating BETWEEN 0 AND 5),
    reviews        integer     NOT NULL DEFAULT 0,
    featured       boolean     NOT NULL DEFAULT false,
    created_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX product_by_collection ON product (collection);

CREATE TABLE stock (
    slug  text    NOT NULL REFERENCES product (slug),
    size  text    NOT NULL,
    units integer NOT NULL CHECK (units >= 0),
    sort  integer NOT NULL,
    PRIMARY KEY (slug, size)
);
