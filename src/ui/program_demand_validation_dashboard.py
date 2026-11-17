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
        "Validation Error Summary"
    )

    error_summary = (
        calibration[
            "error_summary"
        ]
    )

    overall_error = (
        calibration[
            "overall_error"
        ]
    )

    error_rows = [
        {
            "Reliability":
                "Overall",
            "Average Absolute Error":
                overall_error,
        }
    ]

    for (
        reliability,
        error,
    ) in error_summary.items():

        error_rows.append(
            {
                "Reliability":
                    reliability,
                "Average Absolute Error":
                    error,
            }
        )

    error_df = pd.DataFrame(
        error_rows
    )

    st.dataframe(
        error_df,
        width="stretch",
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