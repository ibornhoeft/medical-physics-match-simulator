"""
application_distribution_dashboard.py
"""

import pandas as pd
import streamlit as st


def render_application_distribution_dashboard():

    calibration = (
        st.session_state.get(
            "latest_calibration_metrics"
        )
    )

    if calibration is None:

        st.info(
            "Run a simulation first."
        )

        return

    analysis = calibration[
        "application_distribution_analysis"
    ]

    st.header(
        "Application Distribution Analysis"
    )

    summary_df = pd.DataFrame(
        analysis["summary"]
    ).T

    st.subheader(
        "Dataset Statistics"
    )

    st.dataframe(
        summary_df,
        width="stretch",
    )

    for (
        dataset_name,
        values,
    ) in analysis[
        "datasets"
    ].items():

        st.subheader(
            dataset_name
        )

        if not values:

            st.warning(
                "No data."
            )

            continue

        df = pd.DataFrame(
            values,
            columns=[
                "Applications"
            ]
        )

        counts = (
            df["Applications"]
            .value_counts()
            .sort_index()
        )

        full_range = pd.RangeIndex(
            start=0,
            stop=int(
                counts.index.max()
            ) + 1,
        )

        counts = counts.reindex(
            full_range,
            fill_value=0,
        )

        st.bar_chart(counts)