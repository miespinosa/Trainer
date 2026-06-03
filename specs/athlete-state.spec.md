# Athlete State Engine

## Goal

Maintain a dynamic representation of the athlete's physiological state.

---

## Inputs

- activities
- ftp
- sleep score
- hrv
- weight

---

## Outputs

- ctl
- atl
- tsb
- readiness_score

---

## Rules

- CTL uses 42-day exponential decay
- ATL uses 7-day exponential decay
- TSB = CTL - ATL

---

## Acceptance Criteria

- athlete state updates after activity ingestion
- ctl recalculates correctly
- readiness decreases after poor sleep