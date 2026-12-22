# Medical Physics Residency Match Simulator

This project is a calibrated Monte Carlo simulation framework for modeling the **MedPhys Match** (National Matching Services) using a **two-factor applicant competency model**, **capacity-constrained iterative interview allocation**, and the **applicant-proposing Gale–Shapley stable matching algorithm**.

> **Disclaimer:** This project is intended for informational and educational purposes only. Simulation outputs do not constitute advising or admission guarantees.

---

## Overview

Residency applicants in medical physics face strategic trade-offs across therapy and diagnostic imaging tracks, PhD-only eligibility restrictions, heterogeneous program evaluation criteria, and logistical interview caps. This framework simulates full multi-institution Match cycles calibrated against historical **2020–2026 NMS Match statistics** and **CAMPEP/SDAMPP residency disclosure data**.

### Key Capabilities
- **Two-Factor Applicant Strength Model:** Evaluates candidates across orthogonal **Research** and **Clinical** percentile dimensions mapped to five empirically weighted program archetypes (`Ultra-Research` through `Pure Clinical`)
- **Iterative Offer-and-Decline Interview Dynamics:** Enforces per-applicant interview attendance caps (`max_interviews_per_applicant = 20`) with dynamic waitlist backfill and desirability-scaled interview capacity (excluding non-Match programs from the 20-interview Match ceiling)
- **Conditioning on Observed Interview Outcomes:** Locks in confirmed 2027 Match interview invites (`Invited`) pre-interview and bypasses `Rejected` / `Ghosted` programs without deleting them from your saved Rank Order List, with outcome-aware SQLite hashing
- **Calibrated Bayesian Strength & Program Weight Estimator:** Infers posterior Research and Clinical strength distributions from confirmed interview invites and declines, reverse-engineers individual program research weights (\(w_j\)) with 1-click override saving, and auto-syncs `Applied` programs from the tracker as `Pending`
- **Applicant-Proposing Gale–Shapley Matching:** Produces provably stable matchings between ranked applicants and programs
- **Multi-Core 2D Strength Sensitivity Sweep & Auto-Resume:** Evaluates Research × Clinical grids in warm parallel waves with Wave 0 pooled rendering, collapsible Bayesian posterior-weighted overall funnel & geographic probability map, dynamic cell text scaling, live mid-sweep click drill-downs, periodic SQLite checkpointing, and a global sidebar **Stop Running Simulation** control with rerun auto-resume
- **Side-by-Side Paired "What-If" ROL Comparison:** Tests rank-order edits, additions, and removals against your baseline Rank Order List using paired Common Random Numbers (`run_paired_simulation`) with persistent What-If state across browser reloads
- **Multi-Year Historical Calibration (2020–2026) & Runtime Telemetry:** Validates simulated demand ratios, acceptable applicant counts, position fill rates, and match rates against historical NMS cycles alongside per-version execution benchmarks
- **Interactive Program Explorer, Geographic Maps & In-App Guide:** Track residency applications across a unified pipeline (`Not Interested` through `Ranked`), visualize North America program maps, and consult the built-in tab-by-tab User Guide

---

## Project Structure

```text
medical-physics-match-simulator/
├── app.py                          # Streamlit interactive dashboard entry point
├── CHANGELOG.md                    # Release history through v1.3.2
├── pyproject.toml                  # Package metadata & pytest settings (v1.3.2)
├── requirements.txt                # Python dependencies
├── docs/
│   ├── architecture.md             # System architecture & module layout
│   ├── V2_ARCHITECTURE.md          # v2.0.0 FastAPI + React/TypeScript specification
│   ├── METHODOLOGY.md              # Mathematical formulation & simulation pipeline
│   └── CALIBRATION_REPORT.md       # 2020–2026 historical validation & calibration results
├── data/
│   ├── programs/
│   │   ├── programs.json           # Multi-year residency metadata, NMS history & coordinates
│   │   └── program_statistics.json # Public CAMPEP/SDAMPP residency statistics
│   ├── match_statistics/
│   │   └── match_statistics.json   # Historical NMS Match aggregate benchmarks (2020–2026)
│   └── examples/
│       └── sample_preferences.json # Anonymized example applicant rank-order list
├── scripts/                        # Database builder, geocoding CLI & publication analysis scripts
├── src/
│   ├── models/                     # Domain entities (Applicant, Program, SimulationConfig)
│   ├── simulation/                 # Monte Carlo engine, outcome conditioning & Gale–Shapley match
│   ├── data/                       # Year-aware loaders, geocoder & outcome-aware SQLite pooling
│   ├── analysis/                   # Calibration metrics, demand validation & Bayesian estimator
│   └── ui/
│       ├── guide_expander.py       # Tab-ordered interactive User Guide & FAQ
│       ├── sidebar_controls.py     # Persistent sidebar simulation & calibration controls
│       ├── simulation/             # Runner view, live results, warm-pool 2D sweep & history
│       ├── programs/               # Explorer, pipeline editor, map, ROL editor & estimator
│       └── calibration/            # Multi-year calibration, fit & runtime benchmark dashboards
└── tests/                          # Automated unit & integration tests
```

---

## Quickstart

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch the interactive simulator
streamlit run app.py
```

On first launch, if no local preference file exists in `data/applicants/`, the simulator automatically generates a starter `data/applicants/user_preferences.json` populated with 12 randomized 2027 Match programs (excluded from Git) so you can immediately customize your pipeline and Rank Order List.

---

## Running Tests

```bash
pytest
```