-- Extend activities table with Strava metadata
ALTER TABLE activities ADD COLUMN strava_activity_id BIGINT UNIQUE;
ALTER TABLE activities ADD COLUMN name TEXT;
ALTER TABLE activities ADD COLUMN activity_type TEXT;
ALTER TABLE activities ADD COLUMN duration_seconds INTEGER;
ALTER TABLE activities ADD COLUMN normalized_power NUMERIC(7,2);
ALTER TABLE activities ADD COLUMN average_power NUMERIC(7,2);

-- Strava OAuth tokens per athlete
CREATE TABLE strava_tokens (
    athlete_id      UUID PRIMARY KEY REFERENCES athletes(id),
    strava_athlete_id BIGINT NOT NULL UNIQUE,
    access_token    TEXT NOT NULL,
    refresh_token   TEXT NOT NULL,
    expires_at      TIMESTAMPTZ NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_strava_tokens_strava_id ON strava_tokens(strava_athlete_id);
