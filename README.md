# Medical Physics Residency Match Simulator

This project is calibrated Monte Carlo simulation framework for modeling the **MedPhys Match** (National Matching Services) using a **two-factor applicant competency model**, **capacity-constrained iterative interview allocation**, and the **applicant-proposing Gale–Shapley stable matching algorithm**.

> **Disclaimer:** This project is intended for informational and educational purposes only. Simulation outputs do not constitute advising or admission guarantees.

---

## Overview

Residency applicants in medical physics face strategic trade-offs across therapy and diagnostic imaging tracks, PhD-only eligibility restrictions, heterogeneous program evaluation criteria, and logistical interview caps. This framework simulates full multi-institution Match cycles calibrated against historical **2020–2026 NMS Match statistics** and **CAMPEP/SDAMPP residency disclosure data**.

### Key Capabilities
- **Two-Factor Applicant Strength Model:** Evaluates candidates across orthogonal **Research** and **Clinical** percentile dimensions mapped to five empirically weighted program archetypes (`Ultra-Research` through `Pure Clinical`)
- **Iterative Offer-and-Decline Interview Dynamics:** Enforces per-applicant interview attendance caps (`max_interviews_per_applicant = 20`) with dynamic waitlist backfill and desirability-scaled interview capacity
- **Applicant-Proposing Gale–Shapley Matching:** Produces provably stable matchings between ranked applicants and programs
- **Multi-Core 2D Strength Sensitivity Sweep:** Evaluates Research × Clinical grids in progressive parallel waves with live heatmap convergence and click-to-inspect cell drill-downs
- **Side-by-Side Paired "What-If" ROL Comparison:** Tests rank-order edits, additions, and removals against your baseline Rank Order List using paired Common Random Numbers (`run_paired_simulation`) to eliminate Monte Carlo noise
- **Multi-Year Historical Calibration (2020–2026):** Validates simulated applicant demand ratios, acceptable applicant counts, position fill rates, and match rates against historical NMS cycles
- **Interactive Program Explorer & Geographic Maps:** Track residency applications across a unified pipeline (`Not Interested` through `Ranked`), visualize programs across North America, and inspect post-simulation geographic match probability heatmaps
- **Live Convergence & SQLite Trial Pooling:** Streams cumulative match odds and tier probabilities in real time while pooling identical parameter runs in SQLite

---

## Project Structure

```text
medical-physics-match-simulator/
├── app.py                          # Streamlit interactive dashboard entry point
├── pyproject.toml                  # Package metadata & pytest settings
├── requirements.txt                # Python dependencies
├── docs/
│   ├── architecture.md             # System architecture & module layout
│   ├── METHODOLOGY.md              # Mathematical formulation & simulation pipeline
│   └── CALIBRATION_REPORT.md       # 2020–2026 historical validation & calibration results
├── data/
│   ├── programs/
│   │   ├── programs.json           # Multi-year residency metadata, NMS history & coordinates
│   │   └── program_statistics.json # Public CAMPEP/SDAMPP residency statistics
│   ├── match_statistics/
│   │   └── match_statistics.json   # Historical NMS Match aggregate benchmarks (2020–2026)
│   ├── configs/                    # Baseline, optimistic, and pessimistic YAML presets
│   └── examples/
│       └── sample_preferences.json # Anonymized example applicant rank-order list
├── scripts/                        # Database builder, geocoding CLI & batch analysis scripts
├── src/
│   ├── models/                     # Domain entities (Applicant, Program, SimulationConfig)
│   ├── simulation/                 # Monte Carlo engine, interview loop & Gale–Shapley match
│   ├── data/                       # Year-aware loaders, geocoder & SQLite pooling store
│   ├── analysis/                   # Calibration metrics, demand validation & Bayesian estimator
│   ├── output/                     # CSV & figure export utilities
│   └── ui/
│       ├── sidebar_controls.py     # Global simulation & calibration sidebar controls
│       ├── simulation/             # Runner view, live results, 2D strength sweep & history
│       ├── programs/               # Program explorer, pipeline editor, North America map & ROL editor
│       └── calibration/            # Multi-year calibration & distribution fit dashboards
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