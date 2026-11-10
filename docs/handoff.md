# Project Handoff

## Project

Medical Physics Residency Match Simulator

## Purpose

Estimate probability of matching into a medical
physics residency.

Supports:

1. Generic simulations
2. Personalized simulations

## Current Status

Personalized simulation functioning.

Real residency programs loaded from:

data/programs/programs.json

Personal applicant ranking loaded from:

data/applicants/ian_preferences.json

SQLite database:

data/database/simulation_results.db

Streamlit frontend:

app.py

## Major Findings

Synthetic model:

20-30 lower-desirability applications
appeared sufficient for high match probability.

Personalized model:

Strength 0.60:
~81%

Strength 0.65:
~91%

Strength 0.70:
~97%

Strength 0.75:
~99%

Strength 0.80:
~99.8%

## Important Modeling Assumptions

screening_noise_std = 0.25

ranking_noise_std = 0.50

Interviews modeled per position,
not per program.

Applicant strength is an abstract percentile,
not derived from publications, GPA, degree type,
or clinical experience.

## Current Weaknesses

Non-match programs not yet modeled.

Offer timing not modeled.

Applicant preference editor incomplete.

Database schema incomplete.

## Immediate Next Tasks

1. Clean database design.
2. Finish preference editor.
3. Add run metadata.
4. Add match-code support.
5. Refactor source tree.

## Proposed Source Layout

src/

    models/

    data/

    simulation/

    analysis/

    output/

    ui/

    system/