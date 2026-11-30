# Private Project Roadmap & TODO

## Immediate Next Steps
- [ ] Run updated 2027 rank-order list simulation (`R = 0.70, C = 0.20`, `trials >= 1000`) and inspect new cumulative match curve & top matched destinations
- [ ] Run 2D Research × Clinical Strength Sensitivity Sweep on the updated ROL
- [ ] Prepare AAPM abstract / poster figures from `docs/METHODOLOGY.md` and `docs/CALIBRATION_REPORT.md`

## Completed Milestones
- [x] Two-factor orthogonal z-score strength model (`Research` vs. `Clinical`) across 5 program archetypes
- [x] Iterative offer-and-decline interview cap (`max_interviews_per_applicant = 20`) with waitlist backfill
- [x] Desirability-scaled interview capacity (`interview_desirability_slope = 0.40`) & noisy applicant ranking selectivity (`applicant_rank_rate = 0.95 ± 0.06`)
- [x] Year-aware NMS Match participation filter (`match_code_{year} is not None`)
- [x] Out-of-sample multi-year calibration & validation across 2020–2026 cycles
- [x] SQLite trial pooling, 2D sensitivity sweep, and persistent CSV exports
- [x] Privacy sanitization (`data/examples/sample_preferences.json`) and modular `src/` package refactor

## Future Research Extensions
- [ ] Track-restricted preference modeling (single-track Therapy vs. Imaging vs. dual-track applicants)
- [ ] Institutional multi-track application bundling (portal-level application sharing across tracks at the same institution)
- [ ] Dynamic program rank thresholds based on post-interview score cutoffs