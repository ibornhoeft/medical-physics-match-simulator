"""
program_demand_dashboard.py
"""

import streamlit as st
import pandas as pd


def render_program_demand_dashboard():

    st.header(
        "Program Demand Validation"
    )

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

    program_df = (
        calibration[
            "program_applications"
        ]
    )

    st.subheader(
        "Most Applied-To Programs"
    )

    st.dataframe(
        program_df
        .sort_values(
            "Applications",
            ascending=False,
        )
        .head(25),
        width="stretch",
    )

    st.subheader(
        "Least Applied-To Programs"
    )

    st.dataframe(
        program_df
        .sort_values(
            "Applications",
            ascending=True,
        )
        .head(25),
        width="stretch",
    )

    st.subheader(
        "Applications Per Program"
    )

    histogram_data = (
        program_df[
            "Applications"
        ]
        .value_counts()
        .sort_index()
    )

    st.bar_chart(
        histogram_data
    )

    st.subheader(
        "Applications Per Position"
    )

    histogram_data = (
        program_df[
            "Applications Per Position"
        ]
        .round()
        .value_counts()
        .sort_index()
    )

    st.bar_chart(
        histogram_data
    )