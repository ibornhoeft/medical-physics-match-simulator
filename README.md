# Medical Physics Residency Match Simulator

A calibrated Monte Carlo simulation framework for modeling the **MedPhys Match** (National Matching Services) using a **two-factor applicant competency model**, **capacity-constrained iterative interview allocation**, and the **applicant-proposing Gale–Shapley stable matching algorithm**.

## Overview

Residency applicants in medical physics face complex strategic trade-offs across therapy and diagnostic imaging tracks, PhD-only eligibility restrictions, heterogeneous program evaluation criteria, and logistical interview caps. This framework simulates full multi-institution Match cycles calibrated against historical **2020–2026 NMS Match statistics** and **CAMPEP/SDAMPP residency disclosure data**.

### Key Capabilities
- **Two-Factor Applicant Strength Model:** Evaluates candidates across orthogonal **Research** and **Clinical** percentile dimensions mapped to five empirically weighted program archetypes (`Ultra-Research` through `Pure Clinical`).
- **Iterative Offer-and-Decline Interview Dynamics:** Enforces per-applicant interview attendance caps (`max_interviews_per_applicant = 20`) with dynamic waitlist backfill and desirability-scaled interview capacity.
- **Applicant-Proposing Gale–Shapley Matching:** Produces provably stable matchings between ranked applicants and programs.
- **Multi-Year Historical Calibration (2020–2026):** Validates simulated applicant demand ratios, acceptable applicant counts, position fill rates, and match rates against historical NMS cycles.
- **Interactive Streamlit Analytics & Sensitivity Sweeps:** Includes a rank-order list (ROL) editor, cumulative match probability funnel, 2D Research × Clinical sensitivity matrix, Bayesian strength estimator, and reproducible SQLite experiment pooling.

---

## Project Structure

```text
medical-physics-match-simulator/
├── app.py                          # Streamlit interactive dashboard entry point
├── pyproject.toml                  # Package metadata
├── requirements.txt                # Pinned Python dependencies
├── docs/
│   ├── METHODOLOGY.md              # Mathematical formulation & simulation pipeline
│   └── CALIBRATION_REPORT.md       # 2020–2026 historical validation & calibration results
├── data/
│   ├── programs/
│   │   ├── programs.json           # Multi-year residency program metadata & NMS history
│   │   └── program_statistics.json # Public CAMPEP/SDAMPP residency statistics
│   └── examples/
│       └── sample_preferences.json # Anonymized example applicant rank-order list
├── src/
│   ├── models/                     # Core domain entities & SimulationConfig
│   ├── simulation/                 # Monte Carlo engine, interview loop & Gale-Shapley match
│   ├── data/                       # Year-aware program/preference loaders & SQLite store
│   ├── analysis/                   # Calibration diagnostics, demand validation & estimator
│   ├── output/                     # CSV & figure generation utilities
│   └── ui/                         # Streamlit interactive views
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

On first launch, if no local preference file exists in `data/applicants/`, the simulator automatically loads `data/examples/sample_preferences.json`. To customize your own private rank list locally, edit the **My Ranking List** tab in the app (saved locally to `data/applicants/user_preferences.json`, which is excluded from Git).

---

## Running Tests

```bash
pytest
```