"""
program_demand_validation_dashboard.py
"""

import pandas as pd
import streamlit as st


def render_program_demand_validation_dashboard():

    st.header(
        "2020 Program Demand Validation"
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

    validation_df = (
        calibration[
            "program_demand_2020_df"
        ]
    )

    st.subheader(
        "Programs Eligible For Comparison"
    )

    st.metric(
        "Programs",
        len(validation_df),
    )

    st.subheader(
        "Most Applied-To Programs"
    )

    st.dataframe(
        validation_df
        .sort_values(
            "2020 Applications",
            ascending=False,
        )
        .head(25),
        width="stretch",
    )

    st.subheader(
        "Simulated vs 2020 Applications"
    )

    st.scatter_chart(
        validation_df.set_index(
            "Program"
        )[
            [
                "2020 Applications",
                "Simulated Applications",
            ]
        ]
    )

    st.subheader(
        "Distribution of Applications Received By Programs in the 2020 Match"
    )

    st.bar_chart(
        validation_df[
            "2020 Applications"
        ]
        .value_counts()
        .sort_index()
    )

    st.subheader(
        "Distribution of Applications Received By Programs in the Simulation"
    )

    st.bar_chart(
        validation_df[
            "Simulated Applications"
        ]
        .value_counts()
        .sort_index()
    )

    st.subheader(
        "Full Comparison Table"
    )

    st.dataframe(
        validation_df.sort_values(
            "2020 Applications",
            ascending=False,
        ),
        width="stretch",
    )