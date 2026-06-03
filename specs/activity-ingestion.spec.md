# Activity Ingestion Engine

## Goal

Receive cycling activities from Strava via webhooks, derive Training Stress Score (TSS), persist the activity, and trigger athlete state recalculation.

---

## Context

Strava provides two integration mechanisms:

1. **Webhook Subscription** — Strava pushes event notifications when an athlete creates, updates, or deletes an activity.
2. **Activity Detail API** — After receiving a webhook event, we fetch full activity data (including power stream if available).

The ingestion pipeline must handle the full flow: receive event → fetch detail → calculate TSS → persist → update state.

---

## Inputs

### Webhook Event (from Strava)

- `object_type`: "activity" or "athlete"
- `object_id`: Strava activity ID
- `aspect_type`: "create", "update", or "delete"
- `owner_id`: Strava athlete ID
- `subscription_id`: our subscription ID
- `event_time`: unix timestamp

### Activity Detail (fetched from Strava API)

- `id`: Strava activity ID
- `name`: activity name
- `type`: activity type (Ride, Run, etc.)
- `start_date`: ISO timestamp
- `moving_time`: seconds
- `elapsed_time`: seconds
- `distance`: meters
- `average_watts`: average power (if power meter present)
- `weighted_average_watts`: normalized power (if available)
- `has_power_meter`: boolean

### Power Stream (fetched from Strava API, optional)

- Array of second-by-second power values
- Used for precise NP and TSS calculation when available

---

## Outputs

- Persisted activity with calculated TSS
- Updated athlete state (CTL/ATL/TSB/readiness)

---

## TSS Calculation Rules

TSS (Training Stress Score) quantifies the training load of a single activity relative to the athlete's FTP.

### Formula

```
Intensity Factor (IF) = Normalized Power (NP) / FTP
TSS = (duration_seconds × NP × IF) / (FTP × 3600) × 100
```

Simplified:
```
TSS = (duration_seconds × NP²) / (FTP² × 3600) × 100
```

### Normalized Power (NP) derivation

When power stream is available:
1. Calculate 30-second rolling average of power
2. Raise each value to the 4th power
3. Take the mean
4. Take the 4th root

When only `weighted_average_watts` is available from Strava:
- Use it directly as NP

When no power data is available:
- Estimate TSS from duration and average heart rate (future)
- For MVP: use duration-based heuristic: `TSS = moving_time_hours × 50` (moderate effort assumption)

### Constraints

- TSS must be >= 0
- FTP must be > 0 (required from athlete inputs)
- If FTP is unknown, activity is stored but TSS defaults to duration heuristic

---

## Strava Webhook Flow

### Subscription Validation

Strava sends a GET request to validate the webhook endpoint:
- We respond with the `hub.challenge` value to confirm ownership

### Event Processing

1. Receive POST webhook event
2. Verify `object_type == "activity"` and `aspect_type == "create"`
3. Look up internal athlete by `owner_id` (Strava athlete ID)
4. Fetch activity detail from Strava API using athlete's access token
5. Fetch power stream if `has_power_meter` is true
6. Calculate TSS
7. Persist activity
8. Update athlete state via engine

### Token Management

- Store Strava OAuth tokens per athlete (access_token, refresh_token, expires_at)
- Refresh access token if expired before API calls

---

## Data Model Additions

### strava_tokens table

- athlete_id (FK → athletes)
- strava_athlete_id (integer, unique)
- access_token (text)
- refresh_token (text)
- expires_at (timestamptz)

### activities table (extend existing)

- Add: strava_activity_id (bigint, nullable, unique)
- Add: name (text, nullable)
- Add: activity_type (text, nullable)
- Add: duration_seconds (integer, nullable)
- Add: normalized_power (numeric, nullable)
- Add: average_power (numeric, nullable)

---

## Acceptance Criteria

1. Webhook validation endpoint responds correctly to Strava challenge
2. Activity create events trigger full ingestion pipeline
3. TSS is calculated correctly from NP and FTP when power data is available
4. TSS falls back to duration heuristic when no power data exists
5. Athlete state updates after activity ingestion
6. Duplicate activities (same strava_activity_id) are rejected or idempotent
7. Expired tokens are refreshed before API calls
8. Non-cycling activities are stored but do not update state (future: support runs)

---

## Scope Boundaries

### In scope
- Strava webhook subscription validation
- Activity create event processing
- TSS calculation from power data
- Duration-based TSS fallback
- Token storage and refresh
- Activity persistence with Strava metadata

### Out of scope
- Activity update/delete handling (defer)
- Heart rate based TSS estimation
- Manual activity upload
- Multi-sport TSS models
- Strava OAuth flow (assume tokens are provisioned manually for MVP)
