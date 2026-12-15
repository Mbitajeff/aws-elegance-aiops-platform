CREATE TABLE app_user (
    id            uuid        PRIMARY KEY,
    email         text        NOT NULL UNIQUE,   -- stored lower-case
    name          text        NOT NULL,
    password_hash text        NOT NULL,          -- scrypt, see app.passwords
    created_at    timestamptz NOT NULL DEFAULT now()
);
