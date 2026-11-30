import streamlit as st
import pandas as pd

from src.data.program_loader import (
    load_programs,
)

from src.analysis.historical_distribution_analysis import (
    build_historical_distribution_analysis,
)

def render_historical_distribution_dashboard():

    analysis = (
        build_historical_distribution_analysis(
            load_programs()
        )
    )

    st.header(
        "Historical Distribution Analysis"
    )

    st.dataframe(
        analysis[
            "summary_df"
        ],
        width="stretch",
    )

    summary_df = analysis[
        "summary_df"
    ]

    st.subheader(
        "Mean Applications by Year"
    )

    mean_df = summary_df.pivot(
        index="Year",
        columns="Dataset",
        values="mean",
    )

    st.line_chart(
        mean_df
    )

    st.subheader(
        "Standard Deviation by Year"
    )

    std_df = summary_df.pivot(
        index="Year",
        columns="Dataset",
        values="std",
    )

    st.line_chart(
        std_df
    )

    st.subheader(
        "Skewness by Year"
    )

    skew_df = summary_df.pivot(
        index="Year",
        columns="Dataset",
        values="skewness",
    )

    st.line_chart(
        skew_df
    )

    st.subheader(
        "Sample Size by Year"
    )

    count_df = summary_df.pivot(
        index="Year",
        columns="Dataset",
        values="count",
    )

    st.line_chart(
        count_df
    )