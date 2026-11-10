"""
aggregate.py

Append experiment results to
master aggregate datasets.
"""

from pathlib import Path
import csv


AGGREGATE_DIR = Path(
    "data/outputs/aggregate"
)

AGGREGATE_DIR.mkdir(
    parents=True,
    exist_ok=True,
)


def append_heatmap_results(
    output_rows,
):
    """
    Append heatmap data to
    all_heatmap_results.csv
    """

    output_file = (
        AGGREGATE_DIR
        / "all_heatmap_results.csv"
    )

    file_exists = (
        output_file.exists()
    )

    with open(
        output_file,
        "a",
        newline="",
    ) as csvfile:

        writer = csv.writer(
            csvfile
        )

        if not file_exists:

            writer.writerow(
                [
                    "strength",
                    "applications",
                    "match_probability",
                    "average_interviews",
                ]
            )

        writer.writerows(
            output_rows
        )


def append_threshold_table(
    rows,
):
    """
    Append threshold table data.
    """

    output_file = (
        AGGREGATE_DIR
        / "all_threshold_tables.csv"
    )

    file_exists = (
        output_file.exists()
    )

    with open(
        output_file,
        "a",
        newline="",
    ) as csvfile:

        writer = csv.writer(
            csvfile
        )

        if not file_exists:

            writer.writerow(
                [
                    "strength",
                    "apps_for_50pct",
                    "apps_for_75pct",
                    "apps_for_90pct",
                    "apps_for_95pct",
                    "apps_for_99pct",
                ]
            )

        writer.writerows(
            rows
        )


def append_metadata(
    config,
    run_name,
    runtime_seconds,
):
    """
    Append metadata from each run.
    """

    output_file = (
        AGGREGATE_DIR
        / "all_metadata.csv"
    )

    file_exists = (
        output_file.exists()
    )

    with open(
        output_file,
        "a",
        newline="",
    ) as csvfile:

        writer = csv.writer(
            csvfile
        )

        if not file_exists:

            writer.writerow(
                [
                    "run_name",
                    "parameter",
                    "value",
                ]
            )

        writer.writerow(
            [
                run_name,
                "runtime_seconds",
                runtime_seconds,
            ]
        )

        for key, value in vars(
            config
        ).items():

            writer.writerow(
                [
                    run_name,
                    key,
                    value,
                ]
            )