"""
calibration_dashboard.py

Displays Market Calibration diagnostics and exports market_calibration.csv.
"""

from pathlib import Path
import pandas as pd
import streamlit as st


def render_calibration_dashboard() -> None:
    st.subheader("Calibration Diagnostics")

    out_path = Path("data/outputs/market_calibration.csv")
    calibration = st.session_state.get("latest_calibration_metrics")

    if calibration is None:
        if out_path.exists():
            st.caption("Loaded saved Market Calibration table from disk.")
            st.dataframe(pd.read_csv(out_path), width="stretch", hide_index=True)
        else:
            st.info("Run a simulation in Calibration Mode first.")
        return

    df = pd.DataFrame(
        [
            {
                "Metric": "Avg Applications",
                "Simulated": round(calibration["applications_avg"], 2),
                "2026 Target": 25.3,
                "2025 Target": "-",
                "2024 Target": "-",
                "2023 Target": "-",
                "2022 Target": "-",
            },
            {
                "Metric": "Min Applications",
                "Simulated": calibration["applications_min"],
                "2026 Target": 1,
                "2025 Target": "-",
                "2024 Target": "-",
                "2023 Target": "-",
                "2022 Target": "-",
            },
            {
                "Metric": "Max Applications",
                "Simulated": calibration["applications_max"],
                "2026 Target": 105,
                "2025 Target": "-",
                "2024 Target": "-",
                "2023 Target": "-",
                "2022 Target": "-",
            },
            {
                "Metric": "Avg Interviews",
                "Simulated": round(calibration["interviews_avg"], 2),
                "2026 Target": 3.6,
                "2025 Target": "-",
                "2024 Target": "-",
                "2023 Target": "-",
                "2022 Target": "-",
            },
            {
                "Metric": "Min Interviews",
                "Simulated": calibration["interviews_min"],
                "2026 Target": 0,
                "2025 Target": "-",
                "2024 Target": "-",
                "2023 Target": "-",
                "2022 Target": "-",
            },
            {
                "Metric": "Max Interviews",
                "Simulated": calibration["interviews_max"],
                "2026 Target": 15,
                "2025 Target": "-",
                "2024 Target": "-",
                "2023 Target": "-",
                "2022 Target": "-",
            },
            {
                "Metric": "Avg Rankings (Acceptable Applicants)",
                "Simulated": round(calibration["ranked_programs_avg_acceptable"], 2),
                "2026 Target": 9.7,
                "2025 Target": 9.0,
                "2024 Target": 9.7,
                "2023 Target": 9.6,
                "2022 Target": 9.4,
            },
            {
                "Metric": "Applicant Rankings Submitted",
                "Simulated": round(calibration["applicant_rankings_avg"], 2),
                "2026 Target": 9.7,
                "2025 Target": 9.0,
                "2024 Target": 9.7,
                "2023 Target": 9.6,
                "2022 Target": 9.4,
            },
            {
                "Metric": "Max Rankings",
                "Simulated": calibration["ranked_programs_max"],
                "2026 Target": 100,
                "2025 Target": 61,
                "2024 Target": 96,
                "2023 Target": 113,
                "2022 Target": 103,
            },
            {
                "Metric": "Match Rate",
                "Simulated": round(100 * calibration["match_rate"], 1),
                "2026 Target": 56.9,
                "2025 Target": "-",
                "2024 Target": "-",
                "2023 Target": "-",
                "2022 Target": "-",
            },
            {
                "Metric": "Match Rate For Acceptable Applicants",
                "Simulated": round(100 * calibration["match_rate_acceptable"], 1),
                "2026 Target": 56.9,
                "2025 Target": round(171 / 254 * 100, 1),
                "2024 Target": round(156 / 231 * 100, 1),
                "2023 Target": round(146 / 224 * 100, 1),
                "2022 Target": round(133 / 180 * 100, 1),
            },
            {
                "Metric": "Match Rate (Ranked Applicants)",
                "Simulated": round(100 * calibration["match_rate_ranked_applicants"], 1),
                "2026 Target": 56.9,
                "2025 Target": round(171 / 254 * 100, 1),
                "2024 Target": round(156 / 231 * 100, 1),
                "2023 Target": round(146 / 224 * 100, 1),
                "2022 Target": round(133 / 180 * 100, 1),
            },
            {
                "Metric": "Position Fill Rate",
                "Simulated": round(100 * calibration["position_fill_rate"], 1),
                "2026 Target": 98.0,
                "2025 Target": round(171 / 181 * 100, 1),
                "2024 Target": round(156 / 167 * 100, 1),
                "2023 Target": round(146 / 155 * 100, 1),
                "2022 Target": round(133 / 143 * 100, 1),
            },
            {
                "Metric": "Unique Acceptable Applicants / Position",
                "Simulated": round(
                    calibration["unique_acceptable_applicants_per_position"], 2
                ),
                "2026 Target": round(315 / 199, 2),
                "2025 Target": round(254 / 181, 2),
                "2024 Target": round(231 / 167, 2),
                "2023 Target": round(224 / 155, 2),
                "2022 Target": round(180 / 143, 2),
            },
            {
                "Metric": "Applicants Ranked / Position",
                "Simulated": round(calibration["applicants_ranked_per_position"], 2),
                "2026 Target": 11.2,
                "2025 Target": 10.7,
                "2024 Target": 10.4,
                "2023 Target": 10.7,
                "2022 Target": 9.7,
            },
            {
                "Metric": "Interviews / Position",
                "Simulated": round(calibration["interviews_per_position"], 2),
                "2026 Target": 14.7,
                "2025 Target": "-",
                "2024 Target": "-",
                "2023 Target": "-",
                "2022 Target": "-",
            },
            {
                "Metric": "Rankings / Position",
                "Simulated": round(calibration["rankings_per_position"], 2),
                "2026 Target": 11.2,
                "2025 Target": "-",
                "2024 Target": "-",
                "2023 Target": "-",
                "2022 Target": "-",
            },
            {
                "Metric": "Acceptable Applicants",
                "Simulated": calibration["acceptable_applicants"],
                "2026 Target": 315,
                "2025 Target": 254,
                "2024 Target": 231,
                "2023 Target": 224,
                "2022 Target": 180,
            },
            {
                "Metric": "Applications Received Per Position",
                "Simulated": round(
                    calibration["applications_received_per_position"], 2
                ),
                "2026 Target": 65.9,
                "2025 Target": "-",
                "2024 Target": "-",
                "2023 Target": "-",
                "2022 Target": "-",
            },
        ]
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)

    st.dataframe(df, width="stretch", hide_index=True)

    st.subheader("Distribution of Applications Submitted by Each Applicant")
    apps_df = pd.DataFrame(calibration["application_counts"], columns=["Applications"])
    app_counts = apps_df["Applications"].value_counts().sort_index()
    app_counts = app_counts.reindex(
        pd.RangeIndex(start=0, stop=int(app_counts.index.max()) + 1), fill_value=0
    )
    st.bar_chart(app_counts)

    st.subheader("Interview Count Distribution")
    int_df = pd.DataFrame(calibration["interview_counts"], columns=["Interviews"])
    int_counts = int_df["Interviews"].value_counts().sort_index()
    int_counts = int_counts.reindex(
        pd.RangeIndex(start=0, stop=int(int_counts.index.max()) + 1), fill_value=0
    )
    st.bar_chart(int_counts)

    st.subheader("Ranked Program Distribution")
    rk_df = pd.DataFrame(calibration["ranked_program_counts"], columns=["Ranked Programs"])
    rk_counts = rk_df["Ranked Programs"].value_counts().sort_index()
    rk_counts = rk_counts.reindex(
        pd.RangeIndex(start=0, stop=int(rk_counts.index.max()) + 1), fill_value=0
    )
    st.bar_chart(rk_counts)