# Basic Conversational Coaching

## Goal

Provide natural language coaching interaction where the athlete can ask questions and receive contextual responses grounded in their physiological state, training patterns, and coaching insights.

---

## Context

This is the athlete-facing interface to the coaching intelligence built in capabilities 1-6. It combines structured coaching insights with an LLM to produce natural, conversational responses.

The LLM is a presentation layer — all coaching logic remains deterministic in upstream engines. The LLM's role is to communicate insights naturally, not to generate novel coaching advice.

---

## Inputs

- Athlete message (free text)
- Current `AthleteState`
- `FatigueAssessment`
- `PatternAssessment`
- `CoachingInsights`

---

## Outputs

- `CoachingResponse` containing:
  - `message`: natural language response to the athlete
  - `insights_used`: list of insight sources that informed the response

---

## Architecture

### LLM Provider Interface

```python
class LLMProvider(Protocol):
    async def generate(self, system_prompt: str, user_message: str) -> str: ...
```

### MVP Implementation: Ollama

- Uses Ollama HTTP API (OpenAI-compatible endpoint)
- Model: llama3.1:8b (or configurable)
- Endpoint: http://localhost:11434/v1/chat/completions
- Fallback: if Ollama unavailable, return coaching insights summary directly

### System Prompt Construction

The system prompt includes:
- Role definition (endurance coach)
- Current athlete state (CTL, ATL, TSB, readiness)
- Fatigue assessment summary
- Pattern assessment summary
- Generated coaching insights
- Constraints (stay grounded in data, don't invent metrics)

---

## Conversation Rules

1. Responses must be grounded in athlete state data
2. The LLM must not invent physiological metrics
3. If the athlete asks something outside training scope, redirect politely
4. Keep responses concise (2-4 sentences for simple questions)
5. Reference specific metrics when relevant (e.g., "your CTL is 52")

---

## Fallback Behavior

If LLM is unavailable:
- Return `CoachingInsights.summary` + `suggested_action` as the response
- Mark response as `fallback: true`

This ensures the system is always functional regardless of LLM availability.

---

## Acceptance Criteria

1. Athlete can send a message and receive a contextual response
2. Response references actual athlete state data
3. System works without LLM (fallback to structured insights)
4. System prompt includes current physiological context
5. LLM provider is swappable via interface
6. Response includes which insights informed it

---

## Scope Boundaries

### In scope
- Single-turn conversational responses
- Context-grounded LLM responses
- Fallback without LLM
- Ollama integration
- System prompt construction from athlete context

### Out of scope
- Multi-turn conversation memory
- Conversation history persistence
- Voice interface
- Proactive notifications
- Training plan generation via LLM
- Fine-tuning or RAG
