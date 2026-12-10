-- Messages refusés par l'ingestion (WG-24) : topic invalide, JSON illisible, champ non conforme
-- au contrat WG-14 (docs/spec-mqtt.md) ou sensor_id du message différent de celui du topic.
-- Le message brut est gardé pour pouvoir analyser le refus.

CREATE TABLE IF NOT EXISTS rejected_messages (
    id          BIGSERIAL   PRIMARY KEY,
    topic       TEXT,
    reason      TEXT        NOT NULL,
    payload     TEXT,
    received_at TIMESTAMPTZ NOT NULL DEFAULT now()  -- heure d'arrivée en base
);

CREATE INDEX IF NOT EXISTS rejected_messages_date
    ON rejected_messages (received_at DESC);
