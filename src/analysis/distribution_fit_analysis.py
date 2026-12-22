"""
distribution_fit_analysis.py

Fits candidate probability distributions
to historical application data.
"""

from pathlib import Path

import pandas as pd
import numpy as np

from scipy import stats


OUTPUT_DIR = Path(
    "data/outputs"
)


def fit_distribution(
    values,
    distribution_name,
):
    values = np.asarray(values)

    if len(values) < 5:
        return None

    if distribution_name == "normal":

        params = stats.norm.fit(
            values
        )

        ks = stats.kstest(
            values,
            lambda x: stats.norm.cdf(
                x,
                loc=params[0],
                scale=params[1],
            ),
        )

    elif distribution_name == "lognormal":

        if np.any(values <= 0):
            return None

        params = stats.lognorm.fit(
            values
        )

        ks = stats.kstest(
            values,
            lambda x: stats.lognorm.cdf(
                x,
                *params,
            ),
        )

    elif distribution_name == "gamma":

        if np.any(values <= 0):
            return None

        params = stats.gamma.fit(
            values
        )

        ks = stats.kstest(
            values,
            lambda x: stats.gamma.cdf(
                x,
                *params,
            ),
        )

    elif distribution_name == "weibull":

        if np.any(values <= 0):
            return None

        params = stats.weibull_min.fit(
            values
        )

        ks = stats.kstest(
            values,
            lambda x: stats.weibull_min.cdf(
                x,
                *params,
            ),
        )

    elif distribution_name == "exponential":

        params = stats.expon.fit(
            values
        )

        ks = stats.kstest(
            values,
            lambda x: stats.expon.cdf(
                x,
                *params,
            ),
        )

    elif distribution_name == "negative_binomial":

        mean_val = np.mean(values)

        var_val = np.var(values)

        if var_val <= mean_val:
            return None

        p = mean_val / var_val

        r = (
            mean_val * p
            / (1 - p)
        )

        ks = stats.kstest(
            values,
            lambda x: stats.nbinom.cdf(
                np.floor(x),
                r,
                p,
            ),
        )

    else:

        return None

    return {
        "Distribution":
            distribution_name,
        "KS Statistic":
            ks.statistic,
        "P Value":
            ks.pvalue,
    }


def build_distribution_fit_analysis():

    raw_df = pd.read_csv(
        OUTPUT_DIR
        / "historical_distribution_raw.csv"
    )

    results = []

    for year in range(
        2020,
        2027,
    ):

        year_df = raw_df[
            raw_df["Year"]
            == year
        ]

        datasets = {
            "therapy_non_phd":
                year_df[
                    (year_df["Track"] == "Therapy")
                    & (~year_df["PhD"])
                ],

            "therapy_phd":
                year_df[
                    (year_df["Track"] == "Therapy")
                    & (year_df["PhD"])
                ],

            "imaging_non_phd":
                year_df[
                    (year_df["Track"] == "Imaging")
                    & (~year_df["PhD"])
                ],

            "imaging_phd":
                year_df[
                    (year_df["Track"] == "Imaging")
                    & (year_df["PhD"])
                ],
        }

        for (
            dataset_name,
            dataset,
        ) in datasets.items():

            values = dataset[
                "Applications"
            ].tolist()

            for dist in [
                "normal",
                # "lognormal",
                # "gamma",
                # "weibull",
                # "exponential",
                "negative_binomial",
            ]:

                fit = fit_distribution(
                    values,
                    dist,
                )

                if fit is None:
                    continue

                results.append(
                    {
                        "Year": year,
                        "Dataset":
                            dataset_name,
                        **fit,
                    }
                )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    results_df = pd.DataFrame(results)
    if results_df.empty:
        return {"results_df": results_df, "best_fit_df": pd.DataFrame()}

    results_df.to_csv(OUTPUT_DIR / "distribution_fit_analysis.csv", index=False)
    best_fit_df = (
        results_df.sort_values("KS Statistic")
        .groupby(["Year", "Dataset"])
        .first()
        .reset_index()
    )

    best_fit_df.to_csv(
        OUTPUT_DIR
        / "distribution_fit_best.csv",
        index=False,
    )

    return {
        "results_df":
            results_df,
        "best_fit_df":
            best_fit_df,
    }