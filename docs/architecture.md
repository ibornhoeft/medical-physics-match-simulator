medical-physics-match-simulator/
├── app.py                          # Thin Streamlit entry point
├── pyproject.toml                  # Package metadata & dependencies
├── README.md                       # Publication-grade overview, math formulation, quickstart
├── docs/
│   ├── METHODOLOGY.md              # Mathematical specification (two-factor strength, Gale-Shapley, calibration)
│   └── CALIBRATION_REPORT.md       # 2020–2026 validation tables & sensitivity methodology
├── data/
│   ├── programs/
│   │   └── programs.json           # Neutral, factual NMS & public residency dataset (no subjective notes)
│   └── examples/
│       └── sample_preferences.json # Anonymized example applicant profile for public repo
├── src/
│   ├── core/                       # Pure domain & simulation engine (zero Streamlit imports)
│   │   ├── config.py               # Single source of truth (SimulationConfig)
│   │   ├── applicant.py            # Two-factor orthogonal z-score strength model
│   │   ├── program.py              # Residency program entity
│   │   ├── interview.py            # Iterative offer-and-decline cap & waitlist backfill
│   │   ├── match.py                # Applicant-proposing Gale-Shapley algorithm
│   │   └── simulation.py           # Monte Carlo trial runner & personal strategy evaluator
│   ├── data/
│   │   ├── program_loader.py       # Year-aware NMS program loader
│   │   ├── preference_loader.py    # Loads user preferences (with fallback to sample_preferences.json)
│   │   └── database.py             # Reproducible SQLite run store & config hashing
│   ├── analysis/
│   │   ├── calibration_metrics.py  # Multi-year NMS calibration diagnostics
│   │   ├── historical_validation.py# Program & group demand ratio validation
│   │   └── strength_estimator.py   # Empirical percentile estimator
│   └── ui/                         # Streamlit presentation layer
│       ├── runner_view.py
│       ├── sweep_view.py
│       ├── ranking_editor.py
│       ├── calibration_view.py
│       ├── validation_view.py
│       └── history_view.py
└── tests/                          # Unit tests for Gale-Shapley stability, interview cap, and strength math