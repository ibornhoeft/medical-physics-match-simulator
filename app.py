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

from src.ui.calibration_dashboard import (
    render_calibration_dashboard,
)

from src.analysis.calibration_metrics import (
    compute_calibration_metrics,
)

from src.ui.program_demand_dashboard import (
    render_program_demand_dashboard,
)

from src.ui.program_demand_validation_dashboard import (
    render_program_demand_validation_dashboard
)

from src.ui.application_distribution_dashboard import (
    render_application_distribution_dashboard,
)

from src.ui.historical_distribution_dashboard import (
    render_historical_distribution_dashboard
)

from src.analysis.historical_distribution_analysis import (
    build_historical_distribution_analysis,
)

from src.ui.distribution_fit_dashboard import (
    render_distribution_fit_dashboard,
)

from src.data.program_repository import (
    get_program_names, 
)

st.set_page_config(
    page_title="Medical Physics Match Simulator",
    layout="wide",
)

# st.title(
#     "Medical Physics Residency Match Simulator"
# )

tab1, tab2, tab3, tab4, tab5, tab6, tab7, tab8, tab9, tab10 = st.tabs(
    [
        "Personalized Simulation",
        "Program Explorer",
        "Simulation History",
        "My Ranking List",
        "Calibration Diagnostics",
        "Program Demand",
        "Historical Demand Validation",
        "Application Distribution Analysis",
        "Historical Application Distribution Analysis",
        "Distribution Fit Analysis"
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

    program_names = get_program_names()

    max_applications = len(
        program_names
    )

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
        value=441,
        step=1,
    )

    avg_applications_per_applicant = (
        st.sidebar.number_input(
            "Avg Applications / Applicant",
            min_value=1.0,
            max_value=float(max_applications),
            value=25.3,
            step=0.1,
            help=(
                "Average number of applications "
                "submitted by each applicant."
            )
        )
    )

    interviews_per_position = (
        st.sidebar.slider(
            "Interviews Per Position",
            min_value=2.0,
            max_value=20.0,
            value=15.25,
            step=0.25,
        )
    )

    program_rank_rate = (
        st.sidebar.slider(
            "Program Rank Rate",
            min_value=0.50,
            max_value=1.00,
            value=0.85,
            step=0.01,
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

    preference_noise_range = (
        st.sidebar.slider(
            "Applicant Preference Noise Range",
            min_value=0.0,
            max_value=1.0,
            value=(0.10, 0.60),
            step=0.05,
        )
    )

    preference_noise_min = (
        preference_noise_range[0]
    )

    preference_noise_max = (
        preference_noise_range[1]
    )

    trials = st.sidebar.number_input(
        "Trials",
        min_value=10,
        max_value=10000,
        value=100,
        step=10,
    )

    application_distribution = (
        st.sidebar.selectbox(
            "Application Distribution",
            options=[
                "normal",
                "negative_binomial",
            ],
            index=1,
        )
    )

    calibration_mode = (
        st.sidebar.checkbox(
            "Calibration Mode",
            value=False,
            help=(
                "Replace the personalized "
                "applicant with an average "
                "synthetic applicant."
            ),
        )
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

        config.program_rank_rate = (
            program_rank_rate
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

        config.preference_noise_min = (
            preference_noise_min
        )

        config.preference_noise_max = (
            preference_noise_max
        )

        config.application_distribution = (
            application_distribution
        )

        config.trials = trials

        # config.match_only = (
        #     match_only
        # )

        matches = 0
        total_interviews = 0
        total_matched_rank = 0
        ranked_matches = 0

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
                personalized=(
                    not calibration_mode
                ),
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

                if (
                    result["matched_rank"]
                    is not None
                ):
                    total_matched_rank += (
                        result["matched_rank"]
                    )
                    ranked_matches += 1

            progress_bar.progress(
                (trial + 1) / trials
            )

        match_probability = (
            matches / trials
        )

        average_interviews = (
            total_interviews / trials
        )

        average_matched_rank = None

        if ranked_matches > 0:
            average_matched_rank = (
                total_matched_rank
                / ranked_matches
            )

        st.session_state[
            "latest_calibration"
        ] = {
            "match_probability":
                match_probability,
            "average_interviews":
                average_interviews,
            "average_matched_rank":
                average_matched_rank,
            "num_applicants":
                num_applicants,
            "avg_applications":
                avg_applications_per_applicant,
        }

        st.session_state[
            "latest_calibration_metrics"
        ] = result[
            "calibration_metrics"
        ]

        elapsed = (
            time.perf_counter()
            - start_time
        )

        #
        # Summary Metrics
        #

        col1, col2, col3, col4 = (
            st.columns(4)
        )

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

            if (
                average_matched_rank
                is not None
            ):
                st.metric(
                    "Avg Match Rank",
                    f"{average_matched_rank:.2f}"
                )
            else:
                st.metric(
                    "Avg Match Rank",
                    "N/A"
                )

        with col4:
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

#
# Tab 5
#

with tab5:

    render_calibration_dashboard()

#
# Tab 6
#

with tab6:

    render_program_demand_dashboard()

#
# Tab 7
#

with tab7:
    
    render_program_demand_validation_dashboard()

#
# Tab 8
#

with tab8:
    render_application_distribution_dashboard()

#
# Tab 9
#

with tab9:
    render_historical_distribution_dashboard()

#
# Tab 10
#

with tab10:
    render_distribution_fit_dashboard()