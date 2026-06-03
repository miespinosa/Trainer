# Fatigue Detection Engine

## Goal

Detect excessive training load accumulation and poor recovery patterns, generating actionable fatigue alerts that protect the athlete from overtraining.

---

## Context

Fatigue detection sits between the Athlete State Engine (which maintains CTL/ATL/TSB/readiness) and the Coaching Insights Engine (which communicates findings to the athlete).

This engine evaluates the current and recent athlete state to identify fatigue risk signals. It does NOT generate natural language — it produces structured fatigue assessments that downstream systems interpret.

---

## Inputs

- Current athlete state (CTL, ATL, TSB, readiness)
- Recent state history (last 7-14 days)
- Latest activity TSS
- Athlete inputs (sleep score, HRV) when available

---

## Outputs

A `FatigueAssessment` containing:

- `fatigue_level`: enum (low, moderate, high, critical)
- `signals`: list of detected fatigue signals with severity
- `recommendation`: enum (proceed, reduce, rest)

---

## Detection Rules

### Signal: Deep Negative TSB

- **Condition**: TSB < -20
- **Severity**: moderate if TSB in [-30, -20), high if TSB < -30
- **Rationale**: Sustained negative TSB indicates accumulated fatigue exceeding fitness gains

### Signal: Acute Load Spike

- **Condition**: Today's TSS > 1.5 × (ATL before activity)
- **Severity**: moderate if ratio in [1.5, 2.0), high if ratio >= 2.0
- **Rationale**: Single sessions far exceeding recent average stress the body disproportionately

### Signal: Chronic Ramp Rate

- **Condition**: CTL increased > 7 points over 7 days
- **Severity**: moderate if increase in (7, 10], high if > 10
- **Rationale**: Ramp rate above ~5-7 CTL/week correlates with injury and overtraining risk

### Signal: Low Readiness Trend

- **Condition**: Readiness < 35 for 3+ consecutive days
- **Severity**: high
- **Rationale**: Persistent low readiness indicates the athlete is not recovering between sessions

### Signal: Poor Sleep Pattern

- **Condition**: Average sleep_score < 40 over last 3 days (when available)
- **Severity**: moderate
- **Rationale**: Poor sleep impairs recovery and amplifies fatigue accumulation

---

## Fatigue Level Derivation

Based on highest severity signal detected:

| Highest Signal Severity | Fatigue Level |
|------------------------|---------------|
| none detected | low |
| moderate | moderate |
| high | high |
| high + multiple signals | critical |

Critical is triggered when 2+ high-severity signals are active simultaneously.

---

## Recommendation Derivation

| Fatigue Level | Recommendation |
|---------------|----------------|
| low | proceed |
| moderate | reduce |
| high | rest |
| critical | rest |

---

## Data Requirements

No new tables required. Fatigue detection reads from:

- `athlete_states` (recent history)
- `activities` (recent TSS values)
- `athlete_inputs` (sleep scores when available)

The assessment is computed on-demand (not persisted) — it reflects current state.

---

## Acceptance Criteria

1. Deep negative TSB (-25) produces at least moderate fatigue level
2. Acute load spike (TSS = 2× ATL) produces at least moderate fatigue level
3. CTL ramp > 7 over 7 days produces at least moderate fatigue level
4. Readiness < 35 for 3+ days produces high fatigue level
5. Multiple high signals produce critical fatigue level
6. Athlete with TSB > 0 and normal readiness produces low fatigue level
7. Recommendation maps correctly from fatigue level
8. Assessment is deterministic given the same inputs

---

## Scope Boundaries

### In scope
- TSB-based fatigue detection
- Acute load spike detection
- Ramp rate detection
- Readiness trend detection
- Sleep pattern detection (when data available)
- Structured fatigue assessment output

### Out of scope
- HRV trend analysis (future — needs more data points)
- Personalized fatigue thresholds (future — needs baseline period)
- Natural language alert generation (Coaching Insights responsibility)
- Fatigue prediction / forecasting
- Recovery time estimation
