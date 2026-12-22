"""
Historical application distribution analysis.

Uses only historical Match data.
No simulation outputs.
"""

from collections import Counter
from statistics import mean, median, pstdev

import pandas as pd


def calculate_mode(values):

    if not values:
        return None

    counts = Counter(values)

    return counts.most_common(1)[0][0]


def calculate_skewness(values):

    n = len(values)

    if n < 3:
        return None

    avg = mean(values)

    std = pstdev(values)

    if std == 0:
        return 0

    third_moment = sum(
        (
            (x - avg) / std
        ) ** 3
        for x in values
    )

    return third_moment / n


def summarize(values):

    if not values:

        return {
            "count": 0,
            "mean": None,
            "median": None,
            "mode": None,
            "std": None,
            "skewness": None,
            "minimum": None,
            "maximum": None,
        }

    return {
        "count": len(values),
        "mean": mean(values),
        "median": median(values),
        "mode": calculate_mode(values),
        "std": (
            pstdev(values)
            if len(values) > 1
            else 0
        ),
        "skewness":
            calculate_skewness(values),
        "minimum": min(values),
        "maximum": max(values),
    }


def build_historical_distribution_analysis(
    programs,
):

    raw_rows = []
    dataset_rows = []
    excluded_rows = []
    questionable_rows = []

    for year in range(2020, 2027):

        datasets = {
            "therapy_non_phd": [],
            "therapy_phd": [],
            "imaging_non_phd": [],
            "imaging_phd": [],
        }

        for program in programs.values():

            if getattr(
                program,
                "historical_group",
                None,
            ) is not None:

                continue

            applications = getattr(
                program,
                f"applications_received_{year}",
                None,
            )

            positions = getattr(
                program,
                f"positions_{year}",
                None,
            )

            match_code = getattr(
                program,
                f"match_code_{year}",
                None,
            )

            track = getattr(
                program,
                "track",
                None,
            )

            phd = getattr(
                program,
                "phd_2027",
                False,
            )

            if (
                applications is None
                or positions is None
                or match_code is None
            ):
                continue

            #
            # Exclude suspicious observations.
            #
            # Programs receiving only a handful
            # of applications are likely:
            #
            # - withdrawn
            # - paused
            # - internal-candidate situations
            # - incomplete reporting
            #
            if applications < 5:

                excluded_rows.append(
                    {
                        "Year": year,
                        "Program": program.name,
                        "Track": track,
                        "Applications": applications,
                        "Positions": positions,
                        "Match Code": match_code,
                    }
                )

                continue

            if positions == 0:

                questionable_rows.append(
                    {
                        "Year": year,
                        "Program": program.name,
                        "Track": track,
                        "Applications": applications,
                        "Positions": positions,
                    }
                )

                continue

            raw_rows.append(
                {
                    "Year": year,

                    "Program":
                        program.name,

                    "Track":
                        track,

                    "PhD":
                        phd,

                    "Applications":
                        applications,

                    "Positions":
                        positions,

                    "Applications Per Position":
                        (
                            applications
                            / positions
                            if positions > 0
                            else None
                        ),

                    "Historical Group":
                        getattr(
                            program,
                            "historical_group",
                            None,
                        ),
                }
            )

            if track == "Therapy":

                if phd:
                    datasets[
                        "therapy_phd"
                    ].append(
                        applications
                    )
                else:
                    datasets[
                        "therapy_non_phd"
                    ].append(
                        applications
                    )

            elif track == "Imaging":

                if phd:
                    datasets[
                        "imaging_phd"
                    ].append(
                        applications
                    )
                else:
                    datasets[
                        "imaging_non_phd"
                    ].append(
                        applications
                    )

        for (
            dataset_name,
            values,
        ) in datasets.items():

            stats = summarize(
                values
            )

            dataset_rows.append(
                {
                    "Year":
                        year,
                    "Dataset":
                        dataset_name,
                    **stats,
                }
            )

    from pathlib import Path
    Path("data/outputs").mkdir(parents=True, exist_ok=True)
    raw_df = pd.DataFrame(
        raw_rows,
        columns=[
            "Year", "Program", "Track", "PhD", "Applications",
            "Positions", "Applications Per Position", "Historical Group",
        ],
    )

    raw_df.to_csv(
        "data/outputs/historical_distribution_raw.csv",
        index=False,
    )

    raw_df.sort_values(
        "Applications"
    ).to_csv(
        "data/outputs/historical_distribution_sorted.csv",
        index=False,
    )

    excluded_df = pd.DataFrame(
        excluded_rows
    )

    excluded_df.to_csv(
        "data/outputs/historical_distribution_excluded.csv",
        index=False,
    )

    questionable_df = pd.DataFrame(
        questionable_rows
    )

    questionable_df.to_csv(
        "data/outputs/historical_distribution_questionable.csv",
        index=False,
    )

    for year in range(
        2020,
        2027,
    ):

        year_df = raw_df[
            raw_df["Year"] == year
        ]

        year_df.to_csv(
            f"data/outputs/historical_distribution_{year}.csv",
            index=False,
        )

    summary_df = pd.DataFrame(
        dataset_rows
    )

    summary_df.to_csv(
        "data/outputs/historical_distribution_summary.csv",
        index=False,
    )

    return {
        "summary_df":
            summary_df,
    }