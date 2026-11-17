# Architecture

## Current

src/

├── analysis/
│   ├── calibration_metrics.py
│   ├── program_demand_metrics.py
│   └── program_demand_validation.py
│
├── data/
│   ├── set_year.py
│   ├── applicant_loader.py
│   ├── program_loader.py
│   └── preferences_repository.py (planned)
│
├── simulation/
│   ├── simulation.py
│   ├── interview.py
│   └── matching.py
│
├── ui/
│   ├── preferences_editor.py
│   ├── calibration_dashboard.py
│   └── program_demand_validation_dashboard.py
│
├── models/
│
└── system/

Data Sources:

data/programs/programs.json
data/match_statistics/match_statistics.json
data/program_statistics/program_statistics.json

Outputs:

data/outputs/
data/database/

## Goal

src/

    models/
        applicant.py
        program.py

    data/
        program_loader.py
        applicant_loader.py
        database.py
        program_repository.py

    simulation/
        matching.py
        interview.py
        simulation.py

    analysis/
        statistics.py
        experiments.py

    output/
        results.py
        ranking_results.py

    ui/
        preferences_editor.py
        program_explorer.py

    system/
        power.py
        version.py