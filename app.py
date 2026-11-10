"""
app.py

Medical Physics Residency Match Simulator

Streamlit frontend.
"""

from collections import Counter
from pathlib import Path
import csv
import time

import pandas as pd
import streamlit as st

from src.config import SimulationConfig
from src.simulation import run_single_simulation

from src.version import (
    get_version,
)

from src.ui.preferences_editor import (
    render_preferences_editor,
)

st.set_page_config(
    page_title="Medical Physics Match Simulator",
    layout="wide",
)

# st.title(
#     "Medical Physics Residency Match Simulator"
# )

tab1, tab2, tab3, tab4 = st.tabs(
    [
        "Personalized Simulation",
        "Program Explorer",
        "Simulation History",
        "My Ranking List",
    ]
)

st.caption(
        f"Simulator Version {get_version()}"
    )

with tab1:

    st.subheader(
        "Run Personalized Simulation"
    )

    st.markdown(
        """
    Personalized Monte Carlo simulation using
    your application list and ranking preferences.
    """
    )

    #
    # Sidebar
    #

    st.sidebar.header(
        "Simulation Parameters"
    )

    applicant_strength = st.sidebar.slider(
        "Applicant Strength",
        min_value=0.20,
        max_value=0.90,
        value=0.50,
        step=0.05,
    )

    num_applicants = st.sidebar.number_input(
        "Applicants",
        min_value=100,
        max_value=1000,
        value=450,
    )

    avg_applications_per_applicant = (
        st.sidebar.number_input(
            "Avg Applications / Applicant",
            min_value=1,
            max_value=100,
            value=26,
        )
    )

    interviews_per_position = (
        st.sidebar.slider(
            "Interviews Per Position",
            min_value=2.0,
            max_value=20.0,
            value=8.0,
            step=0.5,
        )
    )

    screening_noise_std = (
        st.sidebar.slider(
            "Screening Noise",
            min_value=0.0,
            max_value=1.0,
            value=0.25,
            step=0.05,
        )
    )

    interview_noise_std = (
            st.sidebar.slider(
                "Interview Count Noise",
                min_value=0.0,
                max_value=1.0,
                value=0.15,
                step=0.05,
            )
        )

    ranking_noise_std = (
        st.sidebar.slider(
            "Ranking Noise",
            min_value=0.0,
            max_value=1.0,
            value=0.50,
            step=0.05,
        )
    )

    trials = st.sidebar.number_input(
        "Trials",
        min_value=10,
        max_value=10000,
        value=100,
        step=10,
    )

    # match_only = st.sidebar.checkbox(
    #     "Match Programs Only",
    #     value=True,
    # )

    #
    # Run Button
    #

    run_button = st.button(
        "Run Personalized Simulation"
    )

    if run_button:

        start_time = time.perf_counter()

        config = SimulationConfig()

        config.applicant_strength = (
            applicant_strength
        )

        config.num_applicants = (
            num_applicants
        )

        config.avg_applications_per_applicant = (
            avg_applications_per_applicant
        )

        config.interviews_per_position = (
            interviews_per_position
        )

        config.screening_noise_std = (
            screening_noise_std
        )

        config.interview_noise_std = (
            interview_noise_std
        )

        config.ranking_noise_std = (
            ranking_noise_std
        )

        config.trials = trials

        # config.match_only = (
        #     match_only
        # )

        matches = 0

        total_interviews = 0

        matched_programs = Counter()

        progress_bar = st.progress(
            0
        )

        st.write(
            f"Running {trials} trials"
        )

        for trial in range(trials):

            result = run_single_simulation(
                config,
                personalized=True,
            )

            total_interviews += (
                result["interviews"]
            )

            if result["matched"]:

                matches += 1

                if (
                    result["matched_program"]
                    is not None
                ):

                    matched_programs[
                        result["matched_program"]
                    ] += 1

            progress_bar.progress(
                (trial + 1) / trials
            )

        match_probability = (
            matches / trials
        )

        average_interviews = (
            total_interviews / trials
        )

        elapsed = (
            time.perf_counter()
            - start_time
        )

        #
        # Summary Metrics
        #

        col1, col2, col3 = st.columns(3)

        st.write(
            f"Matches: {matches}"
        )

        with col1:

            st.metric(
                "Match Probability",
                f"{100 * match_probability:.2f}%"
            )

        with col2:

            st.metric(
                "Average Interviews",
                f"{average_interviews:.2f}"
            )

        with col3:

            st.metric(
                "Runtime (seconds)",
                f"{elapsed:.1f}"
            )

        #
        # Destination Table
        #

        results = []

        for (
            program,
            count,
        ) in matched_programs.most_common():

            results.append(
                {
                    "Program": program,
                    "Probability": (
                        count / trials
                    ),
                }
            )

        destination_df = pd.DataFrame(
            results
        )

        st.subheader(
            "Top Match Destinations"
        )

        st.dataframe(
            destination_df,
            width="stretch",
        )

        #
        # Save Results
        #

        output_dir = Path(
            "data/outputs/ranking_simulations"
        )

        output_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        output_file = (
            output_dir
            / "streamlit_results.csv"
        )

        with open(
            output_file,
            "w",
            newline="",
        ) as csvfile:

            writer = csv.writer(
                csvfile
            )

            writer.writerow(
                [
                    "program",
                    "probability",
                ]
            )

            for (
                program,
                count,
            ) in matched_programs.items():

                writer.writerow(
                    [
                        program,
                        count / trials,
                    ]
                )

        st.success(
            f"Results saved to {output_file}"
        )

with tab2:

    st.subheader(
        "Program Explorer"
    )

    import json

    with open(
        "data/programs/programs.json",
        "r",
        encoding="utf-8",
    ) as f:

        programs = json.load(f)

    df = pd.DataFrame(
        programs
    )

    track_filter = st.multiselect(
        "Track",
        options=df["track"].dropna().unique(),
        default=df["track"].dropna().unique(),
    )

    df = df[
        df["track"].isin(
            track_filter
        )
    ]

    st.dataframe(
        df,
        width="stretch",
    )

with tab3:

    st.subheader(
        "Simulation History"
    )

    from src.database import (
        initialize_database,
    )

    import sqlite3

    initialize_database()

    conn = sqlite3.connect(
        "data/database/simulation_results.db"
    )

    query = """
    SELECT *
    FROM ranking_simulations
    ORDER BY timestamp DESC
    """

    try:

        history_df = pd.read_sql_query(
            query,
            conn,
        )

        if history_df.empty:

            st.info(
                "No simulation history found yet."
            )

        else:

            st.dataframe(
                history_df,
                width="stretch",
            )

    except Exception as e:

        st.info(
            f"No simulation history found yet.\n\n{e}"
        )

    finally:

        conn.close()

#
# Tab 4
#

with tab4:

    render_preferences_editor()