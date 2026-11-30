"""
program_demand_validation_dashboard.py
"""

import pandas as pd
import streamlit as st


def render_program_demand_validation_dashboard():

    calibration = st.session_state.get("latest_calibration_metrics")

    if calibration is None:
        st.info("Run a simulation first.")
        return

    val_year = calibration.get("validation_year", 2026)

    st.header(f"{val_year} Program Demand Validation")

    validation_df = calibration.get("program_demand_validation_df")

    if validation_df is None or validation_df.empty:
        st.warning(f"No historical application data available for {val_year}.")
        return

    col1, col2 = st.columns(2)
    with col1:
        st.metric("Programs Compared", len(validation_df))
    with col2:
        st.metric(
            "Mean Market-Share Error",
            f"{100 * calibration['overall_error']:.3f}%",
        )

    st.subheader("Validation Error by Historical Reliability")

    error_summary = calibration["error_summary"]
    error_rows = [
        {"Reliability": "Overall", "Average Absolute Error": calibration["overall_error"]}
    ]
    for reliability, error in error_summary.items():
        error_rows.append({"Reliability": reliability, "Average Absolute Error": error})

    st.dataframe(pd.DataFrame(error_rows), width="stretch")

    st.subheader(f"Top 25 Programs ({val_year} Actual vs. Scaled Simulated)")

    display_cols = [
        c for c in [
            "Program",
            "Track",
            "Historical Applications",
            "Scaled Simulated Applications",
            "Simulated Applications",
            "Historical Reliability",
        ]
        if c in validation_df.columns
    ]

    st.dataframe(
        validation_df.sort_values("Historical Applications", ascending=False)[display_cols].head(25),
        width="stretch",
    )

    st.subheader(f"Scaled Simulated vs. {val_year} Actual Applications")

    chart_cols = (
        ["Historical Applications", "Scaled Simulated Applications"]
        if "Scaled Simulated Applications" in validation_df.columns
        else ["Historical Applications", "Simulated Applications"]
    )

    st.scatter_chart(
        validation_df.set_index("Program")[chart_cols]
    )

    st.subheader("Full Comparison Table")

    st.dataframe(
        validation_df.sort_values("Historical Applications", ascending=False),
        width="stretch",
    )

    group_df = calibration.get("group_validation_df")
    if group_df is not None and not group_df.empty:
        st.subheader("Historical Group Validation")
        st.dataframe(
            group_df.sort_values("Absolute Error", ascending=False),
            width="stretch",
        )