# Trainer — AI-Powered Endurance Coaching Platform

Plataforma de coaching de resistencia impulsada por IA que mantiene un modelo fisiológico dinámico de cada atleta y proporciona orientación adaptativa basada en carga de entrenamiento, recuperación, sueño y tendencias de rendimiento a largo plazo.

---

## Tabla de Contenidos

- [Visión General](#visión-general)
- [Arquitectura](#arquitectura)
- [Stack Tecnológico](#stack-tecnológico)
- [Requisitos Previos](#requisitos-previos)
- [Puesta en Marcha](#puesta-en-marcha)
- [Desarrollo Local](#desarrollo-local)
- [API Reference](#api-reference)
- [Ejecución de Tests](#ejecución-de-tests)
- [Estructura del Proyecto](#estructura-del-proyecto)
- [Variables de Entorno](#variables-de-entorno)
- [Integración con Strava](#integración-con-strava)
- [Contribución](#contribución)
- [Licencia](#licencia)

---

## Visión General

El sistema se comporta como un coach de resistencia que entiende al atleta a lo largo del tiempo, en lugar de analizar actividades aisladas. Combina:

- **Carga de entrenamiento** (CTL, ATL, TSB)
- **Estado de recuperación** (sleep, HRV)
- **Detección de fatiga** (señales de sobreentrenamiento)
- **Detección de patrones** (tendencias fisiológicas longitudinales)
- **Coaching conversacional** (respuestas en lenguaje natural con contexto del atleta)

### Conceptos clave

| Métrica | Descripción |
|---------|-------------|
| **CTL** | Chronic Training Load — carga crónica (decaimiento exponencial 42 días) |
| **ATL** | Acute Training Load — carga aguda (decaimiento exponencial 7 días) |
| **TSB** | Training Stress Balance — CTL - ATL (forma/fatiga) |
| **TSS** | Training Stress Score — estrés por actividad basado en potencia |
| **Readiness** | Puntuación 0-100 derivada de TSB + sueño + HRV |

---

## Arquitectura

```
┌─────────────────────────────────────────────────────────────────┐
│                         FastAPI Application                       │
├─────────────┬──────────────┬───────────────┬────────────────────┤
│ Auth Router │ Athlete Router│ Webhook Router│    Chat Router      │
│ (OAuth)     │ (State API)  │ (Strava)      │    (Coaching)       │
└─────┬───────┴──────┬───────┴───────┬───────┴────────┬───────────┘
      │              │               │                │
      ▼              ▼               ▼                ▼
┌──────────┐  ┌───────────┐  ┌─────────────┐  ┌──────────────────┐
│ Strava   │  │  Engine   │  │  Ingestion  │  │ Coaching Pipeline│
│ Client   │  │ (Decay    │  │  Service    │  │                  │
│          │  │  Model)   │  │             │  │ Fatigue Detection│
└──────────┘  └───────────┘  └─────────────┘  │ Pattern Detection│
                                               │ Insight Gen      │
                                               │ LLM Conversation │
                                               └──────────────────┘
      │              │               │                │
      └──────────────┴───────────────┴────────────────┘
                              │
                    ┌─────────▼─────────┐
                    │   PostgreSQL 16    │
                    │                   │
                    │ • athletes        │
                    │ • activities      │
                    │ • athlete_states  │
                    │ • athlete_inputs  │
                    │ • strava_tokens   │
                    └───────────────────┘
```

### Flujo del Pipeline de Coaching

```
User Message
    │
    ▼
[Obtener estado actual del atleta]
    │
    ▼
[Obtener historial reciente (14 días)]
    │
    ▼
[Fatigue Assessment] ──→ Señales: TSB negativo, spike de carga,
    │                      ramp rate, readiness baja, sueño pobre
    ▼
[Pattern Detection] ──→ Patrones: building, plateau, detraining,
    │                     overreaching, freshening
    ▼
[Coaching Insights] ──→ Resumen + acción sugerida
    │
    ▼
[LLM Response] ──→ Respuesta conversacional contextualizada
    │                (fallback a insights estructurados si no hay LLM)
    ▼
CoachingResponse
```

### Capas del sistema

| Capa | Directorio | Responsabilidad |
|------|-----------|-----------------|
| **Domain** | `backend/domain/` | Modelos Pydantic puros (sin I/O) |
| **Engines** | `backend/engine.py`, `fatigue.py`, `patterns.py`, `tss.py` | Lógica de cálculo determinista |
| **Services** | `backend/coaching.py`, `conversation.py`, `ingestion.py` | Orquestación y flujos |
| **Infrastructure** | `backend/repository.py`, `strava_client.py` | Acceso a datos y APIs externas |
| **API** | `backend/*_router.py` | Endpoints HTTP |

---

## Stack Tecnológico

| Componente | Tecnología | Versión |
|-----------|-----------|---------|
| Lenguaje | Python | 3.12+ |
| Framework Web | FastAPI | 0.115.6 |
| Base de Datos | PostgreSQL | 16 |
| Driver BD | asyncpg | 0.30.0 |
| Validación | Pydantic | 2.10.3 |
| HTTP Client | httpx | 0.28.1 |
| Server ASGI | Uvicorn | 0.34.0 |
| LLM (producción) | Groq (Llama 3.1) | — |
| LLM (local) | Ollama | — |
| Tests | pytest + pytest-asyncio | 8.3.4 |
| Contenedores | Docker + Docker Compose | — |

---

## Requisitos Previos

- **Python 3.12+**
- **Docker** y **Docker Compose** (para PostgreSQL y despliegue)
- **Git**
- (Opcional) Cuenta de **Strava** con app registrada para integración
- (Opcional) **Groq API key** o **Ollama** instalado para coaching conversacional

---

## Puesta en Marcha

### 1. Clonar el repositorio

```bash
git clone <url-del-repo>
cd trainer
```

### 2. Configurar variables de entorno

```bash
cp .env.example .env
# Editar .env con tus credenciales
```

### 3. Opción A — Docker Compose (recomendado)

Levanta PostgreSQL + la API con un solo comando:

```bash
docker compose up --build
```

La API estará disponible en `http://localhost:8000`.

### 4. Opción B — Desarrollo local

```bash
# Crear entorno virtual
python -m venv .venv
source .venv/bin/activate

# Instalar dependencias
pip install -e ".[dev]"

# Levantar solo PostgreSQL con Docker
docker compose up db -d

# Ejecutar la API
uvicorn backend.main:app --reload --port 8000
```

### 5. Poblar datos de prueba

Con la base de datos corriendo:

```bash
python scripts/seed.py
```

Esto crea un atleta de prueba con 30 días de historial de entrenamiento simulado. El script imprime el `athlete_id` que puedes usar para probar el chat.

### 6. Verificar

```bash
# Health check
curl http://localhost:8000/health

# Abrir UI de chat
open http://localhost:8000
```

---

## Desarrollo Local

### Comandos frecuentes

```bash
# Activar entorno virtual
source .venv/bin/activate

# Ejecutar API con hot-reload
uvicorn backend.main:app --reload --port 8000

# Levantar PostgreSQL
docker compose up db -d

# Detener PostgreSQL
docker compose down

# Recrear BD desde cero (borra datos)
docker compose down -v && docker compose up db -d

# Ejecutar tests
pytest

# Ejecutar un test específico
pytest tests/test_fatigue.py -v

# Seed de datos
python scripts/seed.py
```

### Migraciones

Las migraciones SQL están en `backend/migrations/` y se ejecutan automáticamente cuando PostgreSQL inicia por primera vez (montadas como `initdb.d`).

Para agregar una nueva migración:

1. Crear archivo `backend/migrations/NNN_descripcion.sql`
2. Recrear la BD: `docker compose down -v && docker compose up db -d`

> **Nota**: En producción se debería usar Alembic para migraciones incrementales.

---

## API Reference

Base URL: `http://localhost:8000`

### Endpoints principales

| Método | Path | Descripción |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/` | UI de chat (HTML) |
| `POST` | `/api/v1/athletes/{id}/activities` | Ingestar actividad manualmente |
| `GET` | `/api/v1/athletes/{id}/state` | Obtener estado actual del atleta |
| `GET` | `/api/v1/athletes/{id}/state/{date}` | Estado por fecha |
| `POST` | `/api/v1/athletes/{id}/chat` | Chat con el coach |
| `GET` | `/api/v1/auth/strava` | Iniciar OAuth con Strava |
| `GET` | `/api/v1/auth/strava/callback` | Callback de OAuth |
| `GET` | `/api/v1/strava/webhook` | Validación de suscripción webhook |
| `POST` | `/api/v1/strava/webhook` | Recibir eventos de Strava |

### Ejemplo: Chat con el coach

```bash
curl -X POST http://localhost:8000/api/v1/athletes/<athlete_id>/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "¿Cómo estoy hoy? ¿Debería hacer un entrenamiento fuerte?"}'
```

Respuesta:
```json
{
  "message": "Your fatigue is building after consistent training...",
  "insights_used": ["deep_negative_tsb", "fitness_building"],
  "fallback": false
}
```

### Ejemplo: Ingestar actividad

```bash
curl -X POST http://localhost:8000/api/v1/athletes/<athlete_id>/activities \
  -H "Content-Type: application/json" \
  -d '{
    "athlete_id": "<athlete_id>",
    "date": "2025-01-15",
    "tss": 85,
    "name": "Tempo Ride",
    "activity_type": "Ride",
    "duration_seconds": 3600
  }'
```

---

## Ejecución de Tests

```bash
# Todos los tests
pytest

# Con output verbose
pytest -v

# Test específico
pytest tests/test_fatigue.py

# Con coverage (requiere pytest-cov instalado)
pytest --cov=backend
```

Los tests están organizados por módulo:

| Archivo | Cobertura |
|---------|-----------|
| `test_engine.py` | Motor de estado (decay model) |
| `test_tss.py` | Cálculo de TSS y Normalized Power |
| `test_fatigue.py` | Detección de fatiga |
| `test_patterns.py` | Detección de patrones |
| `test_coaching.py` | Generación de insights |
| `test_conversation.py` | Pipeline conversacional |
| `test_ingestion.py` | Ingesta de actividades |

---

## Estructura del Proyecto

```
trainer/
├── backend/
│   ├── domain/               # Modelos de dominio (Pydantic)
│   │   ├── athlete_state.py  # AthleteState, Activity, AthleteInputs
│   │   ├── coaching.py       # CoachingInsights, Insight
│   │   ├── fatigue.py        # FatigueAssessment, signals
│   │   ├── ingestion.py      # StravaWebhookEvent, StravaTokens
│   │   └── patterns.py       # PatternAssessment, DetectedPattern
│   ├── migrations/           # SQL migrations (PostgreSQL)
│   │   ├── 001_initial_schema.sql
│   │   └── 002_activity_ingestion.sql
│   ├── static/               # Frontend estático
│   │   └── index.html        # Chat UI
│   ├── main.py               # App entry point + lifespan
│   ├── router.py             # Athlete state API
│   ├── auth_router.py        # Strava OAuth flow
│   ├── chat_router.py        # Coaching chat endpoint
│   ├── webhook_router.py     # Strava webhooks
│   ├── engine.py             # State calculation (exponential decay)
│   ├── tss.py                # TSS calculation from power
│   ├── fatigue.py            # Fatigue detection engine
│   ├── patterns.py           # Pattern detection engine
│   ├── coaching.py           # Coaching insights generation
│   ├── conversation.py       # LLM conversation (Groq/Ollama)
│   ├── ingestion.py          # Activity ingestion pipeline
│   ├── repository.py         # PostgreSQL repository (asyncpg)
│   └── strava_client.py      # Strava API client
├── tests/                    # Test suite
├── scripts/
│   └── seed.py               # Seed de datos de prueba
├── specs/                    # Especificaciones de producto
├── docs/                     # Documentación adicional
├── .env.example              # Template de variables de entorno
├── docker-compose.yml        # PostgreSQL + API
├── Dockerfile                # Build de la API
└── pyproject.toml            # Dependencias y configuración
```

---

## Variables de Entorno

| Variable | Requerida | Descripción | Default |
|----------|-----------|-------------|---------|
| `DATABASE_URL` | Sí | Connection string PostgreSQL | `postgresql://localhost:5432/trainer` |
| `GROQ_API_KEY` | No* | API key de Groq para LLM | — |
| `GROQ_MODEL` | No | Modelo de Groq a usar | `llama-3.1-8b-instant` |
| `OLLAMA_URL` | No* | URL del servidor Ollama local | — |
| `OLLAMA_MODEL` | No | Modelo de Ollama | `llama3.1:8b` |
| `STRAVA_CLIENT_ID` | No** | Client ID de la app Strava | — |
| `STRAVA_CLIENT_SECRET` | No** | Client secret de Strava | — |
| `STRAVA_REDIRECT_URI` | No | URI de callback OAuth | `http://localhost:8000/api/v1/auth/strava/callback` |

\* Se necesita al menos uno (Groq o Ollama) para coaching conversacional. Sin ninguno, el sistema funciona en modo fallback (respuestas estructuradas sin LLM).

\** Necesarios solo para integración con Strava.

---

## Integración con Strava

### Configurar app en Strava

1. Ir a [Strava API Settings](https://www.strava.com/settings/api)
2. Crear una nueva aplicación
3. Configurar Authorization Callback Domain: `localhost` (para desarrollo)
4. Copiar `Client ID` y `Client Secret` al `.env`

### Flujo OAuth

1. El atleta visita `/api/v1/auth/strava`
2. Se redirige a Strava para autorización
3. Strava redirige a `/api/v1/auth/strava/callback`
4. Se almacenan los tokens y se crea el atleta
5. Se redirige al chat con el `athlete_id`

### Webhooks

Para recibir actividades automáticamente:

1. Registrar webhook en Strava API (requiere URL pública, usar ngrok para desarrollo)
2. El endpoint de validación es `GET /api/v1/strava/webhook`
3. Los eventos llegan a `POST /api/v1/strava/webhook`
4. El pipeline de ingesta procesa automáticamente: fetch → TSS → persist → update state

---

## Contribución

### Git workflow

1. Crear rama desde `main`:
   ```bash
   git checkout -b feature/nombre-descriptivo
   ```

2. Commits con mensajes claros:
   ```bash
   git commit -m "feat: add sleep score to readiness calculation"
   git commit -m "fix: handle missing FTP in TSS calculation"
   git commit -m "docs: update API reference"
   ```

   Prefijos: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`

3. Ejecutar tests antes de push:
   ```bash
   pytest
   ```

4. Crear Pull Request contra `main`

### Convenciones de código

- **Type hints** en todas las funciones
- **Docstrings** en módulos y funciones públicas
- **Domain models** siempre en `backend/domain/`
- **Sin lógica de I/O** en domain ni engines
- Tests en `tests/` con prefijo `test_`
- Nombres de archivos en snake_case

### Agregar un nuevo engine

1. Crear modelo de dominio en `backend/domain/nuevo_modulo.py`
2. Crear lógica en `backend/nuevo_modulo.py` (funciones puras)
3. Agregar tests en `tests/test_nuevo_modulo.py`
4. Integrar en el pipeline de coaching si corresponde

---

## Licencia

Pendiente de definir.
