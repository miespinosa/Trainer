# Product Overview

## Vision

Build an AI-powered endurance coaching platform that maintains a dynamic physiological model of each athlete and provides adaptive training guidance based on training load, recovery, sleep, and long-term performance trends.

The system should behave like a knowledgeable endurance coach that understands the athlete over time instead of simply analyzing isolated activities.

---

## Problem

Most fitness and training platforms focus on storing activities and displaying metrics, but they do not maintain a coherent longitudinal model of athlete adaptation.

Athletes often struggle with:

- inconsistent training
- accumulated fatigue
- poor recovery management
- lack of contextual coaching
- generic training plans
- disconnected data across platforms

Current systems rarely combine:

- training load
- recovery state
- sleep quality
- physiological adaptation
- athlete goals
- historical context

into a unified coaching model.

---

## Target Users

Initial target users:

- amateur cyclists
- endurance athletes
- self-coached athletes
- athletes training for gran fondos, endurance races, or FTP improvement

Future target users:

- coaches managing multiple athletes
- triathletes
- runners
- competitive cycling teams

---

## Core Principles

### Physiology First

Training recommendations must be based on physiological state and measurable adaptation, not only language model outputs.

### State-Driven Architecture

The platform revolves around a continuously evolving Athlete State model.

### Longitudinal Context

The system must maintain historical context and evaluate trends over time instead of isolated workouts.

### Explainable Insights

Recommendations and warnings should be understandable and traceable to measurable signals.

### Incremental Adaptation

Training guidance should adapt gradually based on athlete response and recovery patterns.

### Modular Intelligence

The system should evolve through specialized engines and agents with clear responsibilities.

---

## MVP Scope

The MVP focuses on building a reliable physiological state engine and basic coaching capabilities.

### Implementation Priority

1. Athlete State Engine — CTL / ATL / TSB / readiness modeling
2. Activity Ingestion — Strava webhook integration
3. Training Load Calculations — TSS derivation and load accumulation
4. Fatigue Detection — excessive load and poor recovery pattern recognition
5. Physiological Pattern Detection — trend analysis over time
6. Coaching Insights Generation — contextual feedback after activities
7. Basic Conversational Coaching — natural language interaction with athlete context

### Included in MVP

- athlete state tracking
- activity ingestion
- training load calculations
- CTL / ATL / TSB modeling
- readiness score calculation
- fatigue detection
- coaching insights generation
- Strava integration
- basic conversational coaching
- physiological pattern detection

The MVP should support a small group of real athletes and validate coaching usefulness before scaling.

---

## Non Goals

The following are explicitly out of scope for the MVP:

- social networking features
- marketplace functionality
- real-time coaching during workouts
- voice assistant
- advanced nutrition planning
- autonomous AI agents
- wearable integrations beyond initial essentials
- mobile applications
- complex UI dashboards
- predictive race simulation

---

## Tech Decisions

| Concern | Choice | Rationale |
|---------|--------|-----------|
| Backend | Python 3.12 + FastAPI | Async-native, strong typing, AI/ML ecosystem |
| Database | PostgreSQL | Relational integrity for time-series athlete data |
| DB Adapter | asyncpg | High-performance async PostgreSQL driver |
| Validation | Pydantic | Domain model enforcement with type safety |
| AI/LLM | TBD | Coaching insight generation (evaluated per engine) |
| External Data | Strava API | Initial activity source via webhooks |
| Migrations | Alembic | Schema versioning |

---

## Core Concepts

### Athlete State

A dynamic representation of the athlete's physiological condition at a given point in time.

Includes:

- CTL
- ATL
- TSB
- FTP
- readiness
- recovery indicators
- training constraints

### Training Load

Measurement of accumulated training stress and adaptation over time.

Includes:

- TSS
- chronic load
- acute load
- fatigue balance

### Recovery

Evaluation of the athlete's ability to absorb training stress.

Includes:

- sleep quality
- HRV
- fatigue indicators
- recovery trends

### Readiness

A simplified representation of how prepared the athlete is for additional training stress.

### Adaptation

Long-term physiological changes inferred from training consistency, fatigue, and performance progression.

### Coaching Insight

Human-readable interpretation of athlete state and training patterns.

Examples:

- fatigue warnings
- recovery recommendations
- training consistency observations
- adaptation trends

---

## High-Level System Architecture

The platform is composed of modular engines and agents.

### Core Engines

- Activity Ingestion Engine
- Training Load Engine
- Athlete State Engine
- Pattern Detection Engine
- Coaching Insight Engine

### Agents

Initial agent structure:

- Physiology Agent

Future agents:

- Nutrition Agent
- Planning Agent
- Recovery Agent

### Data Sources

Initial:

- Strava

Future:

- Garmin
- Oura
- Whoop
- Apple Health

---

## Initial Features

### Athlete State Tracking

Maintain and update athlete physiological state over time.

### Activity Ingestion

Receive and process activities from Strava webhooks.

### Load Modeling

Calculate CTL, ATL, TSB, and readiness metrics.

### Fatigue Detection

Detect excessive load accumulation and poor recovery patterns.

### Coaching Insights

Generate contextual coaching feedback after activities.

---

## Future Features

- adaptive training plans
- nutrition recommendations
- sleep analysis
- recovery optimization
- event preparation
- coach dashboards
- multi-athlete support
- AI-driven training adjustments
- race performance prediction
- durability analysis
- advanced physiological modeling

---

## Success Criteria

The MVP is successful if:

- athlete state updates reliably after activities
- fatigue and recovery trends are coherent
- generated insights are useful to real athletes
- athletes trust the recommendations
- the system maintains longitudinal context consistently
- the architecture supports future expansion without major redesign
