import pandas as pd
import streamlit as st

# from src.config import SimulationConfig
# from src.simulation import run_single_simulation


def render_calibration_dashboard():

    st.subheader(
        "Calibration Diagnostics"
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

    df = pd.DataFrame(
        [
            {
                "Metric":
                    "Avg Applications",
                "Simulated":
                    round(
                        calibration[
                            "applications_avg"
                        ],
                        2,
                    ),
                "2026 Target":
                    25.3,
                "2025 Target":
                    "-",
                "2024 Target":
                    "-",
                "2023 Target":
                    "-",
                "2022 Target":
                    "-",
            },
            {
                "Metric":
                    "Min Applications",
                "Simulated":
                    calibration[
                        "applications_min"
                    ],
                "2026 Target":
                    1,
                "2025 Target":
                    "-",
                "2024 Target":
                    "-",
                "2023 Target":
                    "-",
                "2022 Target":
                    "-",
            },
            {
                "Metric":
                    "Max Applications",
                "Simulated":
                    calibration[
                        "applications_max"
                    ],
                "2026 Target":
                    105,
                "2025 Target":
                    "-",
                "2024 Target":
                    "-",
                "2023 Target":
                    "-",
                "2022 Target":
                    "-",
            },
            {
                "Metric":
                    "Avg Interviews",
                "Simulated":
                    round(
                        calibration[
                            "interviews_avg"
                        ],
                        2,
                    ),
                "2026 Target":
                    3.6,
                "2025 Target":
                    "-",
                "2024 Target":
                    "-",
                "2023 Target":
                    "-",
                "2022 Target":
                    "-",
            },
            {
                "Metric":
                    "Min Interviews",
                "Simulated":
                    calibration[
                        "interviews_min"
                    ],
                "2026 Target":
                    0,
                "2025 Target":
                    "-",
                "2024 Target":
                    "-",
                "2023 Target":
                    "-",
                "2022 Target":
                    "-",
            },
            {
                "Metric":
                    "Max Interviews",
                "Simulated":
                    calibration[
                        "interviews_max"
                    ],
                "2026 Target":
                    15,
                "2025 Target":
                    "-",
                "2024 Target":
                    "-",
                "2023 Target":
                    "-",
                "2022 Target":
                    "-",
            },
            {
                "Metric":
                    "Avg Ranked Programs",
                "Simulated":
                    round(
                        calibration[
                            "ranked_programs_avg"
                        ],
                        2,
                    ),
                "2026 Target":
                    9.7,
                "2025 Target":
                    9.0,
                "2024 Target":
                    9.7,
                "2023 Target":
                    9.6,
                "2022 Target":
                    9.4,
            },
            {
                "Metric":
                    "Avg Rankings (Acceptable Applicants)",
                "Simulated":
                    round(
                        calibration[
                            "ranked_programs_avg_acceptable"
                        ],
                        2,
                    ),
                "2026 Target":
                    9.7,
                "2025 Target":
                    9.0,
                "2024 Target":
                    9.7,
                "2023 Target":
                    9.6,
                "2022 Target":
                    9.4,
            },
            {
                "Metric":
                    "Applicant Rankings Submitted",
                "Simulated":
                    round(
                        calibration[
                            "applicant_rankings_avg"
                        ],
                        2,
                    ),
                "2026 Target":
                    9.7,
                "2025 Target":
                    9.0,
                "2024 Target":
                    9.7,
                "2023 Target":
                    9.6,
                "2022 Target":
                    9.4,
            },
            {
                "Metric":
                    "Max Rankings",
                "Simulated":
                    calibration[
                        "ranked_programs_max"
                    ],
                "2026 Target":
                    100,
                "2025 Target":
                    61,
                "2024 Target":
                    96,
                "2023 Target":
                    113,
                "2022 Target":
                    103,
            },
            {
                "Metric":
                    "Match Rate",
                "Simulated":
                    round(
                        100
                        * calibration[
                            "match_rate"
                        ],
                        1,
                    ),
                "2026 Target":
                    56.9,
                "2025 Target":
                    "-",
                "2024 Target":
                    "-",
                "2023 Target":
                    "-",
                "2022 Target":
                    "-",
            },
            {
                "Metric":
                    "Match Rate For Acceptable Applicants",
                "Simulated":
                    round(
                        100 *
                        calibration[
                            "match_rate_acceptable"
                        ],
                        1,
                    ),
                "2026 Target":
                    56.9,
                "2025 Target":
                    round(171 / 254 * 100, 1),
                "2024 Target":
                    round(156 / 231 * 100, 1),
                "2023 Target":
                    round(146 / 224 * 100, 1),
                "2022 Target":
                    round(133 / 180 * 100, 1),
            },
            {
                "Metric":
                    "Match Rate (Ranked Applicants)",
                "Simulated":
                    round(
                        100
                        * calibration[
                            "match_rate_ranked_applicants"
                        ],
                        1,
                    ),
                "2026 Target":
                    56.9,
                "2025 Target":
                    round(171 / 254 * 100, 1),
                "2024 Target":
                    round(156 / 231 * 100, 1),
                "2023 Target":
                    round(146 / 224 * 100, 1),
                "2022 Target":
                    round(133 / 180 * 100, 1),
            },
            {
                "Metric":
                    "Position Fill Rate",
                "Simulated":
                    round(
                        100
                        * calibration[
                            "position_fill_rate"
                        ],
                        1,
                    ),
                "2026 Target":
                    98.0,
                "2025 Target":
                    round(171 / 181 * 100, 1),
                "2024 Target":
                    round(156 / 167 * 100, 1),
                "2023 Target":
                    round(146 / 155 * 100, 1),
                "2022 Target":
                    round(133 / 143 * 100, 1),                    
            },
            {
                "Metric":
                    "Unique Acceptable Applicants / Position",
                "Simulated":
                    round(
                        calibration[
                            "unique_acceptable_applicants_per_position"
                        ],
                        2,
                    ),
                "2026 Target":
                    round(
                        315 / 199,
                        2,
                    ),
                "2025 Target":
                    round(254 / 181 * 100, 1),
                "2024 Target":
                    round(231 / 167 * 100, 1),
                "2023 Target":
                    round(224 / 155 * 100, 1),
                "2022 Target":
                    round(180 / 143 * 100, 1),
            },
            {
                "Metric":
                    "Applicants Ranked / Position",
                "Simulated":
                    round(
                        calibration[
                            "applicants_ranked_per_position"
                        ],
                        2,
                    ),
                "2026 Target":
                    11.2,
                "2025 Target":
                    10.7,
                "2024 Target":
                    10.4,
                "2023 Target":
                    10.7,
                "2022 Target":
                    9.7,
            },
            {
                "Metric":
                    "Interviews / Position",
                "Simulated":
                    round(
                        calibration[
                            "interviews_per_position"
                        ],
                        2,
                    ),
                "2026 Target":
                    14.7,
                "2025 Target":
                    "-",
                "2024 Target":
                    "-",
                "2023 Target":
                    "-",
                "2022 Target":
                    "-",                
            },
            {
                "Metric":
                    "Rankings / Position",
                "Simulated":
                    round(
                        calibration[
                            "rankings_per_position"
                        ],
                        2,
                    ),
                "2026 Target":
                    11.2,
                "2025 Target":
                    "-",
                "2024 Target":
                    "-",
                "2023 Target":
                    "-",
                "2022 Target":
                    "-",                    
            },
            {
                "Metric":
                    "Acceptable Applicants",
                "Simulated":
                    calibration[
                        "acceptable_applicants"
                    ],
                "2026 Target":
                    "345 (adjusted from 315)",
                "2025 Target":
                    "254 (unadjusted)",
                "2024 Target":
                    "231 (unadjusted)",
                "2023 Target":
                    "224 (unadjusted)",
                "2022 Target":
                    "180 (unadjusted)",
            },
            {
            "Metric":
                "Applications Received Per Position",
            "Simulated":
                calibration[
                    "applications_received_per_position"
                ],
            "2026 Target":
                65.9,
            "2025 Target":
                "-",
            "2024 Target":
                "-",
            "2023 Target":
                "-",
            "2022 Target":
                "-",
        },
        ]
    )

    # df["2026 Target"] = df["2026 Target"].astype(object)
    # df.loc[df["Metric"] == "Acceptable Applicants", "2026 Target"] = "345 (adjusted from 315)"

    st.dataframe(
        df,
        width="stretch",
    )

    st.subheader(
        "Distribution of Applications Submitted by Each Applicant"
    )

    applications_submitted_df = pd.DataFrame(
        calibration[
            "application_counts"
        ],
        columns=[
            "Applications"
        ],
    )

    counts = (
        applications_submitted_df["Applications"]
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

    # st.subheader(
    #     "Applications Received Per Program"
    # )

    # st.subheader(
    #     "Distribution of Applications Received By Each Program"
    # )

    # applications_received_df = pd.DataFrame(
    #     list(
    #         calibration[
    #             "applications_per_program"
    #         ].values()
    #     ),
    #     columns=["Applications"]
    # )

    # st.bar_chart(
    #     applications_received_df[
    #         "Applications"
    #     ]
    #     .value_counts()
    #     .sort_index()
    # )

    # applications_per_program = (
    #     calibration[
    #         "applications_per_program"
    #     ]
    # )

    # top_programs = pd.DataFrame(
    #     [
    #         {
    #             "Program": program,
    #             "Applications": applications,
    #         }
    #         for (
    #             program,
    #             applications,
    #         )
    #         in applications_per_program.items()
    #     ]
    # )

    # top_programs = (
    #     top_programs
    #     .sort_values(
    #         "Applications",
    #         ascending=False,
    #     )
    # )

    # st.subheader(
    #     "Most Applied-To Programs"
    # )

    # st.dataframe(
    #     top_programs.head(25),
    #     width="stretch",
    # )

    # st.subheader(
    #     "Least Applied-To Programs"
    # )

    # st.dataframe(
    #     top_programs.tail(25),
    #     width="stretch",
    # )

    st.subheader(
        "Interview Count Distribution"
    )

    interviews_df = pd.DataFrame(
        calibration[
            "interview_counts"
        ],
        columns=[
            "Interviews"
        ],
    )

    counts = (
        interviews_df["Interviews"]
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

    st.subheader(
        "Ranked Program Distribution"
    )

    rankings_df = pd.DataFrame(
        calibration[
            "ranked_program_counts"
        ],
        columns=[
            "Ranked Programs"
        ],
    )

    counts = (
        rankings_df["Ranked Programs"]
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

    st.subheader(
        "Raw Metrics"
    )

    st.json(
        calibration
    )