# Physiological Pattern Detection Engine

## Goal

Identify meaningful longitudinal trends in athlete training data — fitness progression, stagnation, detraining, and overreaching patterns — to provide context for coaching decisions.

---

## Context

Pattern detection operates on historical athlete state data (weeks to months). Unlike fatigue detection (which evaluates immediate risk), this engine identifies medium-to-long-term physiological trends that inform training strategy.

It produces structured pattern assessments consumed by the Coaching Insights Engine.

---

## Inputs

- Athlete state history (14-90 days)
- Activity history (frequency, TSS distribution)

---

## Outputs

A `PatternAssessment` containing:

- `patterns`: list of detected patterns with confidence
- `training_phase`: enum representing current phase

---

## Detected Patterns

### Pattern: Fitness Building

- **Condition**: CTL increased steadily over 14+ days (positive slope, R² > 0.7)
- **Confidence**: based on R² of CTL trend line
- **Interpretation**: Athlete is consistently building aerobic base

### Pattern: Fitness Plateau

- **Condition**: CTL change < 2 points over 14+ days (flat slope)
- **Confidence**: high if variance is also low
- **Interpretation**: Training load is maintaining but not progressing

### Pattern: Detraining

- **Condition**: CTL decreased > 5 points over 14 days
- **Confidence**: based on magnitude of decline
- **Interpretation**: Athlete is losing fitness due to insufficient stimulus

### Pattern: Overreaching

- **Condition**: CTL rising AND TSB consistently < -20 for 7+ days
- **Confidence**: based on duration of negative TSB
- **Interpretation**: Functional overreaching — may lead to breakthrough or breakdown

### Pattern: Freshening

- **Condition**: TSB trending positive (rising from negative toward 0 or above) over 7+ days
- **Confidence**: based on TSB slope
- **Interpretation**: Athlete is recovering and building form (taper effect)

---

## Training Phase Derivation

| Dominant Pattern | Training Phase |
|-----------------|---------------|
| Fitness Building | building |
| Fitness Plateau | maintaining |
| Detraining | detraining |
| Overreaching | overreaching |
| Freshening | tapering |
| No clear pattern | unknown |

If multiple patterns are detected, the phase is determined by the highest-confidence pattern.

---

## Trend Calculation

Use simple linear regression on the relevant metric over the analysis window:

- slope: direction and rate of change
- R²: confidence in the trend (how linear the data is)

Minimum data points: 7 days for short-term patterns, 14 days for long-term patterns.

---

## Acceptance Criteria

1. Steadily increasing CTL over 14 days detects fitness_building
2. Flat CTL (< 2 point change) over 14 days detects fitness_plateau
3. CTL drop > 5 over 14 days detects detraining
4. Rising CTL with sustained TSB < -20 detects overreaching
5. TSB rising from negative toward positive detects freshening
6. Training phase maps correctly from dominant pattern
7. Insufficient data (< 7 days) returns empty patterns and unknown phase
8. Assessment is deterministic given the same inputs

---

## Scope Boundaries

### In scope
- CTL trend analysis
- TSB trend analysis
- Training phase classification
- Simple linear regression for trend detection
- Structured pattern output

### Out of scope
- FTP progression detection (future — needs test data)
- Power curve analysis
- Periodization recommendations
- Predictive modeling
- Heart rate drift analysis
