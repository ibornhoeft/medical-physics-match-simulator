# Project Handoff (Private Working State)

## Current Architecture
- **Entry Point:** `app.py` (Streamlit UI with SQLite pooling & 2D Strength Sensitivity Sweep)
- **Domain Models (`src/models/`):**
  - `config.py` — `SimulationConfig` (single source of truth for all calibrated defaults)
  - `applicant.py` — Two-factor orthogonal z-score strength (`research_strength`, `clinical_strength`)
  - `program.py` — Residency program entity
- **Simulation Engine (`src/simulation/`):**
  - `simulation.py` — Monte Carlo trial runner & personal strategy evaluator
  - `interview.py` — Iterative offer-and-decline loop enforcing `max_interviews_per_applicant = 20` + waitlist backfill + desirability-scaled interview capacity
  - `matching.py` — Applicant-proposing Gale–Shapley algorithm
  - `preference_generation.py` — Perceived desirability & PhD-only program filtering
- **Data & Persistence (`src/data/`):**
  - `program_loader.py` — Loads `data/programs/programs.json` filtered by `match_code_{year} is not None`
  - `applicant_loader.py` — Loads local `data/applicants/*.json` with fallback to `data/examples/sample_preferences.json`
  - `database.py` — Reproducible SQLite storage (`data/database/simulation_results.db`) keyed by config + ROL hash
- **Analysis & UI (`src/analysis/`, `src/ui/`):**
  - Multi-year NMS calibration (`2020–2026`), historical demand ratio validation, Bayesian strength estimator, and interactive ROL editor (`preferences_editor.py`)

## Calibrated Baseline Parameters (`SimulationConfig`)
- `num_applicants = 441` (`phd_applicant_rate = 0.60`)
- `avg_applications_per_applicant = 25.30`, `application_dispersion = 2.60`
- `interviews_per_position = 12.50`, `interview_desirability_slope = 0.40`, `max_interviews_per_applicant = 20`
- `program_rank_rate = 0.88`, `applicant_rank_rate = 0.95` (`std = 0.06`)
- `screening_noise_std = 0.25`, `interview_noise_std = 0.15`, `ranking_noise_std = 0.65`
- `preference_noise_min = 0.35`, `preference_noise_max = 0.80`

## Privacy & Git Hygiene
- `.gitignore` excludes `data/applicants/`, `data/database/`, `data/outputs/`, `data/raw/`, `legacy/`, `docs/handoff.md`, `docs/todo.md`, and `docs/file-tree/`.
- Public users automatically load `data/examples/sample_preferences.json`.