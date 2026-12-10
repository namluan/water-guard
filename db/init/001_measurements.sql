-- Table des mesures capteurs : une ligne = un message MQTT accepté.
-- Colonnes = champs du message (README, « Conventions de valeurs »), plus id et received_at.
-- PROVISOIRE (WG-69) : à confirmer avec l'ingestion (WG-24), qui écrira dans cette table.

CREATE TABLE IF NOT EXISTS measurements (
    id               BIGSERIAL PRIMARY KEY,
    sensor_id        TEXT             NOT NULL,
    quantity         TEXT             NOT NULL CHECK (quantity IN ('pressure', 'flow', 'level')),
    value            DOUBLE PRECISION,
    unit             TEXT             NOT NULL CHECK (unit IN ('mH2O', 'L/s', 'm')),
    quality          TEXT             NOT NULL CHECK (quality IN ('GOOD', 'UNCERTAIN', 'BAD')),
    sequence         INTEGER          NOT NULL CHECK (sequence >= 0),
    session          UUID             NOT NULL,
    measurement_date TIMESTAMPTZ      NOT NULL,                -- temps simulé (UTC)
    received_at      TIMESTAMPTZ      NOT NULL DEFAULT now(),  -- heure d'arrivée en base
    -- value vaut null si et seulement si quality = BAD
    CONSTRAINT value_null_si_bad CHECK ((quality = 'BAD') = (value IS NULL)),
    -- QoS 1 peut livrer un message deux fois : clé de déduplication
    CONSTRAINT message_unique UNIQUE (session, sensor_id, sequence)
);

CREATE INDEX IF NOT EXISTS measurements_capteur_date
    ON measurements (sensor_id, measurement_date DESC);
