# Medical Physics Match Simulator

A Monte Carlo simulation framework for investigating medical physics residency match outcomes.

## Purpose

This project estimates how:

- Applicant strength
- Number of applications
- Interview rates
- Program size
- Market competitiveness

affect the probability of matching.

## Model

The simulation approximates:

Applicant Applies
→ Program Selects Interviewees
→ Programs Rank Interviewees
→ Applicants Rank Programs
→ Gale-Shapley Stable Matching
→ Match Outcome

## Running

```bash
pip install -r requirements.txt
python scripts/run_single_simulation.py
python scripts/generate_figures.py
```

## Planned Refactor

Future directory structure:

src/
    models/
    simulation/
    analysis/
    output/
    system/

## Future Improvements

- Multi-position programs
- Program Desirability
- Interview caps
- multiple residency spots
- Historical calibration with MedPhys Match statistics

affect the probability of matching.