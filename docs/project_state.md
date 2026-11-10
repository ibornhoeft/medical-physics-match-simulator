# Medical Physics Residency Simulator

Current Version:
0.1.x

## Purpose

Estimate medical physics residency
match probabilities under both:

1. Generic applicant assumptions.
2. Personalized applicant rankings.

---

## Major Components

### Program Database

data/programs/programs.json

Contains:

- Program name
- Track
- Prestige
- Research activity
- Match status
- Positions

---

### Applicant Database

data/applicants/ian_preferences.json

Contains:

- Applications
- Ranking

---

### Simulation Engine

src/simulation/

- matching.py
- interview.py
- simulation.py

---

### Output

SQLite database

data/database/simulation_results.db

---

### GUI

app.py

Current tabs:

- Personalized Simulation
- Program Explorer
- Simulation History
- Ranking Preferences