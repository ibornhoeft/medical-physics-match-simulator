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

Major recent change:

Program desirability is no longer driven primarily by prestige and research scores.

Historical applicant-ratio data from 2020-2026 Match cycles is now the primary desirability signal.

## Major Findings

### Historical desirability model implemented.

Desirability is now based primarily on
observed applicant behavior from
2020-2026 Match data rather than
prestige/research estimates.

### Synthetic model:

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

## Database

SQLite database:

data/database/simulation_results.db

Current table:

ranking_simulations

Contains:

- timestamp
- strength
- match_probability
- avg_interviews
- trials
- program
- frequency

## Real Program Data

Programs loaded from:

data/programs/programs.json

Current program count:
174 active programs

## Current GUI Tabs

- Personalized Simulation
- Program Explorer
- Simulation History
- My Ranking List

## Repository Status

Git repository initialized.

Before future development:

1. Create .gitignore
2. Commit current state
3. Push to GitHub

Recommended branch:

main

## Known UI Issue

Ranking editor currently allows duplicate ranks.

This does not break simulations but creates poor UX.

Future solution:

Move Up/Move Down controls or drag-and-drop ordering.