CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE athletes (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE activities (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    athlete_id  UUID NOT NULL REFERENCES athletes(id),
    date        DATE NOT NULL,
    tss         NUMERIC(8,2) NOT NULL CHECK (tss >= 0),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE athlete_inputs (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    athlete_id  UUID NOT NULL REFERENCES athletes(id),
    date        DATE NOT NULL,
    ftp         NUMERIC(7,2) NOT NULL CHECK (ftp > 0),
    sleep_score NUMERIC(5,2) NOT NULL CHECK (sleep_score BETWEEN 0 AND 100),
    hrv         NUMERIC(7,2) NOT NULL CHECK (hrv >= 0),
    weight      NUMERIC(6,2) NOT NULL CHECK (weight > 0),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (athlete_id, date)
);

CREATE TABLE athlete_states (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    athlete_id      UUID NOT NULL REFERENCES athletes(id),
    date            DATE NOT NULL,
    ctl             NUMERIC(8,2) NOT NULL DEFAULT 0 CHECK (ctl >= 0),
    atl             NUMERIC(8,2) NOT NULL DEFAULT 0 CHECK (atl >= 0),
    tsb             NUMERIC(8,2) NOT NULL DEFAULT 0,
    readiness_score NUMERIC(5,2) NOT NULL DEFAULT 50 CHECK (readiness_score BETWEEN 0 AND 100),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (athlete_id, date)
);

CREATE INDEX idx_activities_athlete_date ON activities(athlete_id, date);
CREATE INDEX idx_athlete_states_athlete_date ON athlete_states(athlete_id, date);
