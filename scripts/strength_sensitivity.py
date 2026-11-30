"""
Compare pessimistic, baseline, and optimistic
applicant-strength scenarios.

Reads applicant strength values from:

data/configs/pessimistic.yaml
data/configs/baseline.yaml
data/configs/optimistic.yaml
"""

from pathlib import Path
import time

import yaml

from src.models.config import SimulationConfig
from src.analysis.statistics import application_sweep
from src.output.visualization import plot_multiple_results
from src.output.results import (
    save_results_csv,
    save_metadata_csv,
)


CONFIG_DIR = Path("data/configs")


def load_strength(yaml_file):

    with open(yaml_file, "r") as f:
        data = yaml.safe_load(f)

    return data["applicant_strength"]


def main():

    overall_start = time.perf_counter()

    strengths = {
        "Pessimistic": load_strength(
            CONFIG_DIR / "pessimistic.yaml"
        ),
        "Baseline": load_strength(
            CONFIG_DIR / "baseline.yaml"
        ),
        "Optimistic": load_strength(
            CONFIG_DIR / "optimistic.yaml"
        ),
    }

    results = {}

    print()
    print("=" * 60)
    print("Medical Physics Match Strength Sensitivity")
    print("=" * 60)
    print()

    for label, strength in strengths.items():

        scenario_start = time.perf_counter()

        config = SimulationConfig(
            applicant_strength=strength,
        )

        print(
            f"{label}: "
            f"strength={strength:.2f}, "
            f"trials={config.trials}, "
            f"applications="
            f"{config.applications_min}"
            f"-"
            f"{config.applications_max}"
        )

        results[label] = application_sweep(
            config
        )

        elapsed = (
            time.perf_counter()
            - scenario_start
        )

        print(
            f"Completed in "
            f"{elapsed:.1f} seconds"
        )

        print()

    total_elapsed = (
        time.perf_counter()
        - overall_start
    )

    print()
    print(
        f"Total runtime: "
        f"{total_elapsed:.1f} seconds"
    )

    save_results_csv(
        results,
        "strength_sensitivity_results.csv",
    )

    save_metadata_csv(
        config,
        "strength_sensitivity_metadata.csv",
    )

    plot_multiple_results(
        results
    )


if __name__ == "__main__":
    main()