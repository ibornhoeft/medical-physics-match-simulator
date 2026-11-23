"""
application_distribution_analysis.py

Analyze historical application distributions.

The goal is to determine whether:
- applications follow a log-normal distribution,
- therapy and imaging behave differently,
- PhD-only programs behave differently,
- grouped programs distort the distribution.
"""

from statistics import mean, median, pstdev
from collections import Counter

import pandas as pd

def calculate_mode(values):

    if not values:
        return None

    counts = Counter(values)

    return counts.most_common(1)[0][0]

def _safe_stats(values):

    if not values:
        return {
            "count": 0,
            "mean": None,
            "median": None,
            "mode": None,
            "std": None,
            "minimum": None,
            "maximum": None,
            "coefficient_of_variation": None,
        }

    mean_value = mean(values)

    std_value = (
        pstdev(values)
        if len(values) > 1
        else 0
    )

    return {
        "count": len(values),

        "mean": mean_value,

        "median": median(values),

        "mode": calculate_mode(values),

        "std": std_value,

        "minimum": min(values),

        "maximum": max(values),

        "coefficient_of_variation":
            (
                std_value
                / mean_value
                if mean_value > 0
                else None
            ),
    }


def build_application_distribution_analysis(
    programs,
):

    datasets = {
        "therapy_non_phd": [],
        "therapy_phd": [],
        "imaging_non_phd": [],
        "imaging_phd": [],
    }

    for program in programs.values():

        historical_group = getattr(
            program,
            "historical_group",
            None,
        )

        if historical_group is not None:
            continue

        apps = getattr(
            program,
            "applications_received_2020",
            None,
        )

        if apps is None:
            continue

        track = getattr(
            program,
            "track",
            None,
        )

        phd_only = getattr(
            program,
            "phd_2027",
            False,
        )

        if track == "Therapy":

            if phd_only:
                datasets[
                    "therapy_phd"
                ].append(apps)
            else:
                datasets[
                    "therapy_non_phd"
                ].append(apps)

        elif track == "Imaging":

            if phd_only:
                datasets[
                    "imaging_phd"
                ].append(apps)
            else:
                datasets[
                    "imaging_non_phd"
                ].append(apps)

    summary = {}

    for (
        dataset_name,
        values,
    ) in datasets.items():

        summary[
            dataset_name
        ] = _safe_stats(
            values
        )

    summary_df = pd.DataFrame(
        summary
    ).T

    summary_df.to_csv(
        "data/outputs/application_distribution_summary.csv"
    )

    for (
        dataset_name,
        values,
    ) in datasets.items():

        pd.DataFrame(
            values,
            columns=[
                "Applications"
            ],
        ).to_csv(
            f"data/outputs/{dataset_name}.csv",
            index=False,
        )

    return {
        "datasets": datasets,
        "summary": summary,
    }