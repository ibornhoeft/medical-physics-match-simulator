# Version 2.0.0 Architecture Specification (FastAPI + React / TypeScript)

## 1. Strategic Goals
Version `2.0.0` decouples the presentation layer from Streamlit while preserving **100% of the validated Python simulation, persistence, and statistical analysis engine** (`src/models/`, `src/simulation/`, `src/data/`, `src/analysis/`).

### Key Objectives
1. **Zero Core Math Duplication:** Reuse the calibrated `v1.2.5` Monte Carlo, interview cap, Gale–Shapley, Bayesian strength estimator, and outcome-aware SQLite pooling modules unchanged.
2. **Responsive Web & Mobile Readiness:** Build a typed **React + TypeScript** client (`web/`) capable of packaging for **iOS and Android** via Capacitor (or React Native) without rewriting business logic.
3. **High-Performance Interactive Visualizations:**
   - **Zoom-Adaptive 2D Strength Matrix:** Custom canvas/SVG grid where cell typography scales dynamically with zoom level and cell pixel dimensions.
   - **Native Drag-and-Drop Rank Order List (ROL):** Instant client-side reordering (`@dnd-kit`) with live Tier 1 / Tier 2 / Safety cutoff dividers and side-by-side What-If ROL diffing.
   - **Non-Blocking Wave Streaming:** Progressive Monte Carlo and 2D sweep waves streamed over Server-Sent Events (SSE) or WebSockets with instant cancellation and live SQLite pooling.
4. **Multi-Specialty Extensibility:** Abstract specialty configuration schemas (programs, tracks, eligibility flags, interview caps, and desirability priors) so the engine can support both **MedPhys Match (NMS)** and **NRMP Main Residency Match** specialties.

---

## 2. Monorepo Directory Layout

```text
medical-physics-match-simulator/
├── api/                                # FastAPI backend service (v2.0.0)
│   ├── main.py                         # FastAPI app, CORS, lifespan & router registration
│   ├── schemas/                        # Pydantic v2 request/response contracts
│   │   ├── simulation.py               # Single-run, paired What-If & sweep payloads
│   │   ├── preferences.py              # Pipeline statuses, ROL, outcomes & app_settings
│   │   └── programs.py                 # Program metadata, coordinates & filter schemas
│   ├── routers/                        # Modular REST & streaming endpoints
│   │   ├── programs.py                 # GET /api/programs, /api/programs/years
│   │   ├── preferences.py              # GET/PUT /api/preferences
│   │   ├── simulation.py               # POST /api/simulate/stream, POST /api/simulate/paired
│   │   ├── sweep.py                    # POST /api/sweep/stream, GET /api/sweep/cached
│   │   ├── estimator.py                # POST /api/estimate-strength
│   │   └── calibration.py              # Dev-mode validation & SQLite runtime benchmarks
│   └── services/                       # Async job manager & warm ProcessPoolExecutor bridge
│       └── worker_pool.py              # Shared multi-core process pool & cancellation tokens
├── web/                                # React + TypeScript + Vite frontend (v2.0.0)
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   └── src/
│       ├── api/                        # Typed fetch & SSE client hooks
│       ├── types/                      # TypeScript interfaces mirroring api/schemas/
│       ├── components/
│       │   ├── layout/                 # Sidebar controls, guide drawer & tab navigation
│       │   ├── simulation/             # Live wave progress, funnel table & North America map
│       │   ├── sweep/                  # Zoom-adaptive 2D heatmap & click drill-down drawer
│       │   ├── programs/               # Filterable program explorer & drag-and-drop ROL editor
│       │   └── estimator/              # Bayesian posterior charts & outcome toggles
│       └── App.tsx
├── src/                                # Unchanged v1.2.5 core Python domain & simulation engine
│   ├── models/
│   ├── simulation/
│   ├── data/
│   └── analysis/
├── data/                               # Programs JSON, match statistics & local SQLite DB
├── docs/
│   ├── architecture.md                 # v1.x architecture reference
│   ├── V2_ARCHITECTURE.md              # v2.0.0 full-stack API & frontend specification
│   ├── METHODOLOGY.md
│   └── CALIBRATION_REPORT.md
└── tests/                              # Existing engine tests + new FastAPI TestClient suite
```

---

## 3. Core API Endpoints & Streaming Protocol

| Method        | Endpoint                      | Purpose                                                | Backend Module Bridged                           |
| :------------ | :---------------------------- | :----------------------------------------------------- | :----------------------------------------------- |
| `GET`         | `/api/health`                 | Version & worker pool status                           | `src.simulation.version`                         |
| `GET`         | `/api/programs`               | List programs by `year` and `match_only`               | `src.data.program_loader`                        |
| `GET` / `PUT` | `/api/preferences`            | Load & persist user pipeline, ROL, outcomes & settings | `src.data.applicant_loader`                      |
| `POST`        | `/api/simulate/stream`        | Stream live waves + initial SQLite pool via SSE        | `src.simulation.simulation`, `src.data.database` |
| `POST`        | `/api/simulate/paired`        | Stream paired CRN Baseline vs. What-If ROL comparison  | `run_paired_simulation`                          |
| `GET`         | `/api/sweep/cached`           | Load all stored SQLite pooled `(R, C)` grid points     | `find_all_cached_sweep_points`                   |
| `POST`        | `/api/sweep/stream`           | Stream parallel 2D sweep waves with job cancellation   | `run_wave_batch_task`, `finalize_sweep_cell`     |
| `POST`        | `/api/estimate-strength`      | Compute Bayesian Research & Clinical posteriors        | `src.analysis.bayesian_strength`                 |
| `GET`         | `/api/calibration/benchmarks` | Dev-mode SQLite per-version runtime telemetry          | `src.data.database`                              |

### Server-Sent Events (SSE) Wave Contract
Both `/api/simulate/stream` and `/api/sweep/stream` emit structured JSON events:
1. `event: pool_init` — Immediately delivers existing SQLite pooled counts (`wave = 0`) so the UI renders historical pooled metrics at `0 ms`.
2. `event: wave_progress` — Emits cumulative merged metrics after each multi-core wave (`wave`, `total_waves`, `elapsed_seconds`, `cells` / `summary`).
3. `event: complete` — Persists final batch counts to SQLite (`save_simulation_run`), returns the canonical `config_hash`, and closes the stream.

---

## 4. Phased Implementation Plan
- **Phase 1 (API Foundation):** Scaffold `api/` with Pydantic schemas, `GET /api/programs`, `GET/PUT /api/preferences`, `POST /api/estimate-strength`, and `pytest` endpoint tests.
- **Phase 2 (Streaming Simulation & Sweep Engine):** Implement `api/services/worker_pool.py` with job cancellation tokens and SSE endpoints for single simulation, paired What-If ROL comparison, and 2D strength sweeps.
- **Phase 3 (React + TypeScript Client):** Scaffold `web/` with Vite + TypeScript, build the persistent sidebar, drag-and-drop ROL editor, zoom-adaptive 2D heatmap, and interactive map.
- **Phase 4 (Mobile & Multi-Specialty Expansion):** Package `web/` via Capacitor for iOS/Android and introduce specialty configuration packs (e.g., NRMP medical student specialties).