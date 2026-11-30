import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from scipy import stats

from src.analysis.distribution_fit_analysis import (
    build_distribution_fit_analysis,
)

def build_ranked_curve(
    values,
    title,
):

    values = sorted(
        values,
        reverse=True,
    )

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=list(
                range(
                    1,
                    len(values) + 1,
                )
            ),
            y=values,
            mode="lines+markers",
        )
    )

    fig.update_layout(
        title=title,
        xaxis_title="Program Rank",
        yaxis_title="Applications",
    )

    return fig

def build_empirical_cdf(values, title):

    values = np.sort(values)

    y = np.arange(
        1,
        len(values) + 1
    ) / len(values)

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=values,
            y=y,
            mode="lines+markers",
            name="Observed",
        )
    )

    fig.update_layout(
        title=title,
        xaxis_title="Applications",
        yaxis_title="Cumulative Fraction",
    )

    return fig

def build_qq_plot(
    values,
    distribution,
):

    osm, osr = stats.probplot(
        values,
        dist=distribution,
        fit=False,
    )

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=osm,
            y=osr,
            mode="markers",
        )
    )

    return fig

def build_histogram_with_fits(
    values,
    title,
):
    values = np.asarray(values)

    fig = go.Figure()

    bin_width = 5

    fig.add_trace(
        # go.Histogram(
        #     x=values,
        #     # histnorm="probability density",
        #     name="Observed Data",
        #     opacity=0.6,
        #     xbins=dict(
        #         start=0,
        #         end=max(values) + bin_width,
        #         size=bin_width,
        #     ),
        # )
        go.Histogram(
            x=values,
            histnorm="probability density",
            autobinx=True,
            name="Observed Data",
            opacity=0.70,
        )
    )

    x = np.linspace(
        values.min(),
        values.max(),
        500,
    )

    try:

        mu, sigma = stats.norm.fit(
            values
        )

        fig.add_trace(
            go.Scatter(
                x=x,
                y=stats.norm.pdf(
                    x,
                    mu,
                    sigma,
                ),
                mode="lines",
                name="Normal",
            )
        )

    except Exception:
        pass

    try:

        params = (
            stats.lognorm.fit(
                values
            )
        )

        fig.add_trace(
            go.Scatter(
                x=x,
                y=stats.lognorm.pdf(
                    x,
                    *params,
                ),
                mode="lines",
                name="Lognormal",
            )
        )

    except Exception:
        pass

    try:

        params = (
            stats.gamma.fit(
                values
            )
        )

        fig.add_trace(
            go.Scatter(
                x=x,
                y=stats.gamma.pdf(
                    x,
                    *params,
                ),
                mode="lines",
                name="Gamma",
            )
        )

    except Exception:
        pass

    try:

        params = (
            stats.weibull_min.fit(
                values
            )
        )

        fig.add_trace(
            go.Scatter(
                x=x,
                y=stats.weibull_min.pdf(
                    x,
                    *params,
                ),
                mode="lines",
                name="Weibull",
            )
        )

    except Exception:
        pass

    try:
        mean_val = np.mean(values)
        var_val = np.var(values, ddof=1)
        if var_val > mean_val and mean_val > 0:
            r = (mean_val ** 2) / (var_val - mean_val)
            p = r / (r + mean_val)
            k_grid = np.arange(int(values.min()), int(values.max()) + 1)
            fig.add_trace(
                go.Scatter(
                    x=k_grid,
                    y=stats.nbinom.pmf(k_grid, r, p),
                    mode="lines",
                    name="Negative Binomial",
                )
            )

    except Exception:
        pass

    fig.update_layout(
        title=title,
        bargap=0.05,
    )

    return fig

def render_distribution_fit_dashboard():

    analysis = (
        build_distribution_fit_analysis()
    )

    raw_df = pd.read_csv(
        "data/outputs/historical_distribution_raw.csv"
    )

    st.header(
        "Distribution Fit Analysis"
    )

    # st.dataframe(
    #     analysis[
    #         "results_df"
    #     ],
    #     width="stretch",
    # )

    st.subheader(
        "Best Distribution by Dataset and Year"
    )

    st.dataframe(
        analysis[
            "best_fit_df"
        ],
        width="stretch",
    )

    st.subheader(
        "All Distribution Fits"
    )

    st.dataframe(
        analysis[
            "results_df"
        ]
        .sort_values(
            "KS Statistic"
        ),
        width="stretch",
    )

    st.header(
        "2026 Distribution Fits"
    )

    datasets = [
        (
            "Therapy Non-PhD",
            # (raw_df["Year"] == 2026)
            # & 
            (raw_df["Track"] == "Therapy")
            & (~raw_df["PhD"])
        ),
        (
            "Therapy PhD",
            # (raw_df["Year"] == 2026)
            # & 
            (raw_df["Track"] == "Therapy")
            & (raw_df["PhD"])
        ),
        (
            "Imaging Non-PhD",
            # (raw_df["Year"] == 2026)
            # & 
            (raw_df["Track"] == "Imaging")
            & (~raw_df["PhD"])
        ),
        (
            "Imaging PhD",
            # (raw_df["Year"] == 2026)
            # & 
            (raw_df["Track"] == "Imaging")
            & (raw_df["PhD"])
        ),
    ]

    for (
        title,
        mask,
    ) in datasets:

        values = raw_df[
            mask
        ][
            "Applications"
        ].tolist()

        if len(values) < 5:
            continue

        st.plotly_chart(
            build_histogram_with_fits(
                values,
                title,
            ),
            width="stretch",
        )

        st.plotly_chart(
            build_empirical_cdf(
                values,
                title,
            ),
            width="stretch",
        )

        st.plotly_chart(
            build_ranked_curve(
                values,
                title,
            ),
            width="stretch",
        )

        outlier_df = pd.DataFrame(
            {
                "Applications":
                    values
            }
        )

        outlier_df.nlargest(
            10,
            "Applications",
        )

        outlier_df.nsmallest(
            10,
            "Applications",
        )