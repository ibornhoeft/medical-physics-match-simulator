# Current Findings (Version 0.1.0)

## Robustness Studies

The following parameter studies were performed:

- Interviews per program:
  - 8
  - 12
  - 16

- Screening noise:
  - 0.2
  - 0.4
  - 0.6

- Ranking noise:
  - 0.1
  - 0.4

Results were generally robust across interview and screening assumptions.

Ranking noise had a larger effect.

---

## Preliminary Conclusions

For applicants in the approximate strength range:

0.60 - 0.70

the simulator suggests:

- ~15-20 lower-desirability applications may provide approximately 90% match probability.
- ~20-25 lower-desirability applications may provide approximately 95% match probability.

These estimates are model-dependent and require further calibration.

---

## Most Important Uncertainty

Applicant strength appears to be the dominant driver of outcomes.

Future work should focus on calibrating applicant strength to real-world residency applicant characteristics.

---

## Historical Calibration Findings

The simulator now uses historical applicant-ratio data
from 2020-2026 as the primary desirability metric.

This substantially improved alignment between:

- historical demand rankings
- simulated demand rankings

Top simulated programs now closely resemble
historically popular Match programs.

Current work focuses on:

- validation
- historical program grouping
- reliability-weighted error analysis
- year-aware simulation

---

## Planned Improvements

1. Real residency program database.
2. Match vs non-match programs.
3. Geographic preference modeling.
4. Applicant-specific preference noise.
5. Streamlit dashboard.
6. SQLite results database.