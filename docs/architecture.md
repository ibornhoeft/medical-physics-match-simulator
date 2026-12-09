medical-physics-match-simulator/
├── app.py                              # Thin Streamlit entry point & disclaimer
├── pyproject.toml                      # Package metadata & pytest settings
├── README.md                           # Project overview, quickstart & test instructions
├── requirements.txt                    # Python dependencies
├── docs/
│   ├── architecture.md                 # Repository & module architecture
│   ├── METHODOLOGY.md                  # Mathematical specification (two-factor strength, Gale–Shapley)
│   └── CALIBRATION_REPORT.md           # 2020–2026 validation tables & sensitivity calibration
├── data/
│   ├── programs/
│   │   ├── programs.json               # Factual NMS & public residency dataset with coordinates
│   │   └── program_statistics.json     # Public CAMPEP/SDAMPP residency statistics
│   ├── match_statistics/
│   │   └── match_statistics.json       # Historical NMS aggregate benchmarks (2020–2026)
│   └── examples/
│       └── sample_preferences.json     # Reference example applicant profile
├── scripts/
│   ├── build_program_database.py       # Compiles programs.json & geocodes new institutions
│   ├── geocode_programs.py             # CLI wrapper for geocoding North American institutions
│   ├── calibrate_interview_cap.py      # Multi-year C_max calibration sweep
│   └── run_ranking_simulation.py       # Batch CLI ranking simulation runner
├── src/
│   ├── models/                         # Core domain entities (zero Streamlit imports)
│   │   ├── config.py                   # Single source of truth (SimulationConfig)
│   │   ├── applicant.py                # Two-factor orthogonal z-score strength model
│   │   └── program.py                  # Residency program entity
│   ├── simulation/                     # Vectorized Monte Carlo & Gale–Shapley engine
│   │   ├── simulation.py               # Single-trial & paired Common Random Numbers runner
│   │   ├── interview.py                # Iterative offer-and-decline cap & waitlist backfill
│   │   ├── matching.py                 # Applicant-proposing Gale–Shapley algorithm
│   │   ├── preference_generation.py    # Perceived desirability & PhD-only eligibility
│   │   └── version.py                  # Reads version from pyproject.toml
│   ├── data/                           # Persistence, cached loaders & geocoding
│   │   ├── program_loader.py           # Cached year-aware NMS program loader
│   │   ├── program_repository.py       # Program DataFrame & canonical program_id helpers
│   │   ├── applicant_loader.py         # Local user_preferences.json loader & auto-initializer
│   │   ├── geocoder.py                 # North America Nominatim geocoder with institutional overrides
│   │   └── database.py                 # Reproducible SQLite run store & config hashing
│   ├── analysis/                       # Statistical calibration & Bayesian strength estimation
│   │   ├── calibration_metrics.py      # Multi-year NMS calibration diagnostics
│   │   ├── program_demand_validation.py# Program & group demand ratio validation
│   │   └── bayesian_strength.py        # Empirical percentile estimator from interview outcomes
│   └── ui/                             # Modular Streamlit presentation layer
│       ├── sidebar_controls.py         # Simulation & calibration sidebar controls + support link
│       ├── simulation/                 # Runner, live pooling, parallel wave sweep & history
│       ├── programs/                   # Explorer, pipeline editor, map & side-by-side ROL editor
│       └── calibration/                # Market calibration & distribution fit dashboards
└── tests/                              # Unit & integration tests for matching, preferences & simulation