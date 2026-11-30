"""
results.py

Utilities for saving simulation results
and metadata.
"""

from pathlib import Path
import csv
from datetime import datetime

def generate_run_id():

    return datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

def get_experiment_dir(
    experiment_name,
):
    """
    Returns the directory for an experiment.
    """

    return (
        Path("data/outputs/experiments")
        / experiment_name
    )

def save_results_csv(
    results_dict,
    filename,
):
    """
    Save simulation results.
    """

    output_file = (
        Path("data/outputs/csv")
        / filename
    )

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with open(
        output_file,
        "w",
        newline="",
    ) as csvfile:

        writer = csv.writer(
            csvfile
        )

        writer.writerow(
            [
                "scenario",
                "applications",
                "match_probability",
                "average_interviews",
            ]
        )

        for (
            scenario,
            scenario_results,
        ) in results_dict.items():

            for (
                applications,
                probability,
                interviews,
            ) in scenario_results:

                writer.writerow(
                    [
                        scenario,
                        applications,
                        probability,
                        interviews,
                    ]
                )

    print()
    print(
        f"Results saved to:"
    )
    print(
        output_file
    )
    print()

def save_metadata_csv(
    config,
    filename,
    runtime_seconds,
    experiment_name="baseline",
):
    """
    Save simulation settings.
    """

    output_file = (
        get_experiment_dir(
            experiment_name
        )
        / filename
    )

    output_file.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with open(
        output_file,
        "w",
        newline="",
    ) as csvfile:

        writer = csv.writer(
            csvfile
        )

        writer.writerow(
            [
                "run_name",
                filename.replace("_metadata.csv", ""),
            ]
        )

        writer.writerow(
            [
                "parameter",
                "value",
            ]
        )

        writer.writerow(
            [
                "timestamp",
                datetime.now().isoformat(),
            ]
        )

        from src.models.config import (
            SIMULATOR_VERSION
        )

        writer.writerow(
            [
                "simulator_version",
                SIMULATOR_VERSION,
            ]
        )

        writer.writerow(
            [
                "runtime_seconds",
                runtime_seconds,
            ]
        )

        for key, value in vars(config).items():

            writer.writerow(
                [
                    key,
                    value,
                ]
            )

    print(
        f"Metadata saved to:"
    )

    print(
        output_file
    )

    print()