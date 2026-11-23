# TODO

## CURRENT BUG

Ranking Editor Improvements
- Add Move Up button
- Add Move Down button
- Prevent duplicate ranks
- Auto-renumber ranks
- Eventually support drag-and-drop ordering

## Completed / In-Progress Migration
- [x] Remove deprecated `Match?` spreadsheet field; derive participation from `match_code_YEAR is not None`
- [x] Exclude suspicious low-count records (`applications <= 5` or `positions <= 0`) from historical desirability
- [x] Add `has_phd` eligibility filtering to `Applicant` and `applicant_program_preferences()`
- [x] Switch applicant list generation to Negative Binomial (`mean=25.3`, `dispersion=2.6`)
- [x] Generalize `program_demand_validation.py` with scale-invariant market share ratios for any `year`

## High Priority

- **Historical Desirability & Asymmetric PhD Scaling**
  - Rescale `historical_desirability` for `phd_YEAR=True` programs so their intrinsic desirability among eligible PhD candidates isn't double-penalized when non-PhD applicants are filtered out
  - Refine `HISTORICAL_GROUPS` desirability formula (avoid dividing `group_score` linearly by `total_positions` when programs split, e.g., BC Cancer, Duke Therapy, Penn Therapy, Texas Oncology, Mary Bird, Wake Forest, Toronto)
  - Validate grouped programs against historical totals

- **Complete Year-Aware Simulation (`config.year`)**
  - Pass `year=config.year` into `load_programs()` and `compute_calibration_metrics()`
  - Remove remaining `match_program` / `match_program_YEAR` fields once all scripts use `match_code_YEAR is not None`
  - Run historical replay validation across 2020–2026 cycles
  - Add reliability-weighted validation metrics (`High` > `Medium` > `Low` sample sizes)

- **Repository & UI State**
  - `src/data/preferences_repository.py`: implement `add_program()` and `remove_program()` (deduplicate methods)
  - Remove application list concept from personalized simulation (`ian_preferences.json` ranking only)
  - Finish editable ranking interface and store rankings in database
  - Add ranking hash, run names, and run metadata to simulation history
  - Refactor source tree

## Medium Priority

- **Track Preference Modeling (Therapy vs. Imaging)**
  - Model dual-track vs. single-track applicants (since many applicants apply primarily to Therapy or Imaging, while some apply to both)
  - Calibrate track-specific application averages (2026 actuals: Therapy mean = `24.4`, Imaging mean = `8.3`)
- **Dynamic Program Rank Rate**
  - Replace flat `program_rank_rate` coin flip with a minimum interview/strength threshold (reflecting that top programs rank nearly 100% of interviewees while overall rank rate is ~76%)
- **Historical Desirability Noise**
  - Incorporate `historical_applicant_ratio_std` into program desirability draws across Monte Carlo trials
- **UI & Analytics**
  - Program Explorer improvements & desirability analysis
  - Match destination plots

## Low Priority

- Non-match simulation & offer timing simulation
- Mobile UI