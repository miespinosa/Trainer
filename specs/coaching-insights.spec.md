# Coaching Insights Generation Engine

## Goal

Transform structured fatigue assessments and pattern detections into actionable, human-readable coaching insights that explain the athlete's current state and guide next actions.

---

## Context

This engine sits downstream of Fatigue Detection and Pattern Detection. It receives their structured outputs and produces coaching insights — the bridge between raw physiological analysis and athlete-facing communication.

Insights are explainable: each one traces back to a specific signal or pattern.

---

## Inputs

- `FatigueAssessment` (from fatigue detection engine)
- `PatternAssessment` (from pattern detection engine)
- Current `AthleteState`

---

## Outputs

A `CoachingInsights` containing:

- `summary`: one-line overall assessment
- `insights`: list of individual `Insight` items
- `suggested_action`: primary recommendation for the athlete

---

## Insight Structure

Each `Insight` contains:

- `category`: enum (fatigue, pattern, readiness, load)
- `priority`: enum (info, warning, alert)
- `message`: human-readable explanation
- `source`: what signal/pattern generated this insight

---

## Generation Rules

### From Fatigue Assessment

| Fatigue Level | Priority | Summary Template |
|---------------|----------|-----------------|
| low | info | "You're recovering well. Good to train." |
| moderate | warning | "Fatigue is building. Consider an easier session." |
| high | alert | "High fatigue detected. Rest recommended." |
| critical | alert | "Critical fatigue — take a rest day." |

Each fatigue signal generates its own insight with specific messaging:

- `deep_negative_tsb` → "Your fatigue balance is deeply negative ({tsb}). Accumulated stress is high."
- `acute_load_spike` → "Today's session was significantly harder than your recent average."
- `chronic_ramp_rate` → "Training load is ramping faster than recommended ({detail})."
- `low_readiness_trend` → "Your readiness has been low for multiple days. Recovery is lagging."
- `poor_sleep_pattern` → "Sleep quality has been poor recently, impairing recovery."

### From Pattern Assessment

| Pattern | Priority | Message Template |
|---------|----------|-----------------|
| fitness_building | info | "Fitness is trending upward. Consistent work is paying off." |
| fitness_plateau | info | "Fitness has plateaued. Consider progressive overload." |
| detraining | warning | "Fitness is declining. Increase training stimulus." |
| overreaching | warning | "You're in an overreaching phase. Monitor closely." |
| freshening | info | "You're freshening up — form is building." |

### From Athlete State

- If readiness > 70: info — "High readiness. Good day for a hard session."
- If readiness < 30: alert — "Low readiness. Prioritize recovery."

---

## Suggested Action Derivation

Based on fatigue recommendation + pattern context:

| Fatigue Recommendation | Pattern Phase | Suggested Action |
|----------------------|---------------|-----------------|
| proceed | building | "Continue current training progression." |
| proceed | tapering | "Maintain easy volume. You're building form." |
| proceed | * | "Train as planned." |
| reduce | * | "Reduce intensity or volume today." |
| rest | * | "Take a rest day or very easy recovery spin." |

---

## Acceptance Criteria

1. Low fatigue + building pattern produces positive, encouraging insights
2. High fatigue produces alert-priority insights with rest recommendation
3. Each fatigue signal maps to a specific insight message
4. Each detected pattern maps to a specific insight message
5. Suggested action reflects fatigue recommendation
6. Insights are deterministic given the same inputs
7. Empty fatigue signals + no patterns produces minimal positive insight

---

## Scope Boundaries

### In scope
- Fatigue-to-insight mapping
- Pattern-to-insight mapping
- Readiness-based insights
- Suggested action derivation
- Structured insight output

### Out of scope
- Natural language generation via LLM (future — capability #7)
- Personalized tone or language style
- Training plan suggestions
- Workout prescription
- Historical insight comparison
