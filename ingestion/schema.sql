CREATE TABLE IF NOT EXISTS measurements (
    id               BIGSERIAL PRIMARY KEY,
    sensor_id        TEXT NOT NULL,
    quantity         TEXT NOT NULL,
    value            DOUBLE PRECISION,
    unit             TEXT NOT NULL,
    quality          TEXT NOT NULL,
    seq              BIGINT NOT NULL,
    session_id       UUID NOT NULL,
    measurement_date TIMESTAMPTZ NOT NULL,
    received_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    topic            TEXT NOT NULL,
    UNIQUE (session_id, sensor_id, seq)
);

CREATE INDEX IF NOT EXISTS idx_measurements_sensor_date
    ON measurements (sensor_id, measurement_date DESC);

CREATE TABLE IF NOT EXISTS rejected_messages (
    id          BIGSERIAL PRIMARY KEY,
    topic       TEXT,
    reason      TEXT NOT NULL,
    payload     TEXT,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now()
);