# Changelog

All notable changes to the **Medical Physics Residency Match Simulator** are documented in this file.

## [1.3.2] - 2026-12-22

### Added
- **Global Stop Control & Auto-Resume:** Added a global **Stop Running Simulation** button in `sidebar_controls.py` alongside `st.session_state` job tracking (`active_sim_job`, `active_sweep_job`) so accidental widget clicks or tab switches auto-resume in-progress runs while explicit stops halt cleanly.
- **Periodic SQLite Checkpointing:** Single simulations in `runner_view.py` flush incremental delta batches to SQLite at every progress update so stopping a long run preserves all completed trials without double-counting.
- **Shared Outcome & ID Normalization Helpers:** Extracted `src/ui/programs/outcome_sync.py` (preserving detailed Explorer statuses like `"Ranked"` and `"Rejected Outright"` when syncing with the Bayesian Strength Estimator) and `src/ui/simulation/id_utils.py`.
- **Comprehensive Regression Test Suite:** Added `tests/test_audit_regressions.py`, `tests/test_bayesian_and_whatif.py`, `tests/test_sweep_and_app_e2e.py`, and `tests/test_program_loader.py`.

### Fixed
- **Mutual-Ranking Match Guard:** Prevented `KeyError` in `src/simulation/matching.py` when an applicant ranks a program that did not rank them back.
- **Applicant & Script Hardening:** Initialized `Applicant.program_affinity` in `Applicant.__init__`, preserved synthetic applicant affinities in `submit_applications()`, fixed working-directory independence in `get_version()`, and fixed loop indentation in `scripts/build_program_database.py` and `scripts/run_publication_experiments.py`.
- **Empty-Dataset & Connection Safety:** Guarded empty series/DataFrames across `src/analysis/` and `src/ui/calibration/` against `NaN`/`KeyError` crashes and wrapped SQLite connections in `try ... finally: conn.close()`.

## [1.3.0] - 2026-12-21

### Added
- Reverse-engineered per-program research weight ($w_j$) posterior inference (`infer_program_research_weights`) with 1-click override application.
- Collapsible Bayesian posterior-weighted overall sweep expectations, funnel table, cumulative safety curve, and geographic probability map.
- Fragment-isolated Wave 0 pooled sweep initialization (`@st.fragment`) and `docs/V2_ARCHITECTURE.md` specification.

## [1.2.5] - 2026-12-20

### Added
- Observed interview outcome conditioning (`condition_on_outcomes`) with outcome-aware SHA-256 SQLite config hashing.
- Persistent `app_settings` and What-If Rank Order List state in `user_preferences.json`.
- Warm `@st.cache_resource` multiprocessing worker pool, dynamic heatmap text scaling, tab-ordered User Guide, and dev-mode SQLite Runtime Benchmarks.

## [1.2.0] - 2026-12-18

### Added
- Canonical `program_id` migration across loaders, simulation engine, SQLite database, and UI editors.
- Dedicated multi-core wave **Strength Sweep** tab with click-to-inspect drill-downs and per-cell CSV exports.
- Fragment-isolated Rank Order List (ROL) editor with side-by-side Paired Common Random Numbers What-If comparison.

## [1.0.0] - 2026-12-15

### Added
- Initial calibrated Monte Carlo simulator with two-factor applicant strength (`Research` vs. `Clinical`), capacity-constrained interview cap (`max_interviews_per_applicant = 20`), Gale–Shapley matching, multi-year NMS validation (`2020–2026`), and interactive Streamlit UI.