"""
app.py

Medical Physics Residency Match Simulator
Streamlit frontend entrypoint.
"""

import json
import streamlit as st

from src.models.config import SimulationConfig
from src.data.program_repository import get_program_names
from src.simulation.version import get_version

from src.ui.simulation_runner_view import render_simulation_runner_view
from src.ui.program_explorer import render_program_explorer
from src.ui.preferences_editor import render_preferences_editor
from src.ui.strength_estimator import render_strength_estimator
from src.ui.calibration_dashboard import render_calibration_dashboard
from src.ui.program_demand_dashboard import render_program_demand_dashboard
from src.ui.program_demand_validation_dashboard import (
    render_program_demand_validation_dashboard,
)
from src.ui.historical_distribution_dashboard import (
    render_historical_distribution_dashboard,
)
from src.ui.distribution_fit_dashboard import render_distribution_fit_dashboard

default_cfg = SimulationConfig()

year = default_cfg.year
avg_applications_per_applicant = default_cfg.avg_applications_per_applicant
interviews_per_position = default_cfg.interviews_per_position
max_interviews_per_applicant = default_cfg.max_interviews_per_applicant
program_rank_rate = default_cfg.program_rank_rate
phd_applicant_rate = default_cfg.phd_applicant_rate
application_distribution = default_cfg.application_distribution
screening_noise_std = default_cfg.screening_noise_std
interview_noise_std = default_cfg.interview_noise_std
ranking_noise_std = default_cfg.ranking_noise_std
application_dispersion = default_cfg.application_dispersion
default_desirability_std = default_cfg.default_desirability_std
program_weight_noise_std = default_cfg.program_weight_noise_std
interview_desirability_slope = default_cfg.interview_desirability_slope
applicant_rank_rate = default_cfg.applicant_rank_rate
applicant_rank_rate_std = default_cfg.applicant_rank_rate_std
preference_noise_range = (
    default_cfg.preference_noise_min,
    default_cfg.preference_noise_max,
)

st.set_page_config(
    page_title="Medical Physics Match Simulator",
    layout="wide",
)

st.caption(f"Simulator Version {get_version()}")

# Sidebar Parameters
program_names = get_program_names()
max_applications = max(1, len(program_names))

st.sidebar.header("Simulation Parameters")

use_two_factor_strength = st.sidebar.checkbox(
    "Two-Factor Strength (Research vs. Clinical)",
    value=default_cfg.use_two_factor_strength,
    help="Evaluate research-focused and clinical-focused programs using separate Research and Clinical percentiles.",
)

if use_two_factor_strength:
    research_strength = st.sidebar.slider(
        "Research Strength",
        min_value=0.10,
        max_value=0.99,
        value=st.session_state.get(
            "sidebar_research_strength", default_cfg.research_strength
        ),
        step=0.05,
        key="sidebar_research_strength",
    )
    clinical_strength = st.sidebar.slider(
        "Clinical Strength",
        min_value=0.05,
        max_value=0.95,
        value=st.session_state.get(
            "sidebar_clinical_strength", default_cfg.clinical_strength
        ),
        step=0.05,
        key="sidebar_clinical_strength",
    )
    applicant_strength = round(0.5 * (research_strength + clinical_strength), 2)
else:
    applicant_strength = st.sidebar.slider(
        "Applicant Strength",
        min_value=0.20,
        max_value=0.95,
        value=default_cfg.applicant_strength,
        step=0.05,
        help="Estimated competitiveness percentile (e.g. 0.70 = 70th percentile).",
    )
    research_strength = applicant_strength
    clinical_strength = applicant_strength

num_applicants = st.sidebar.number_input(
    "Applicants",
    min_value=100,
    max_value=1000,
    value=default_cfg.num_applicants,
    step=1,
)

trials = st.sidebar.number_input(
    "Trials",
    min_value=10,
    max_value=10000,
    value=250,
    step=10,
)

pool_matching_runs = st.sidebar.checkbox(
    "Pool with matching SQLite runs",
    value=True,
    help="Automatically combine new trials with past SQLite runs that used identical parameters and ranking list.",
)

st.sidebar.divider()

calibration_mode = st.sidebar.checkbox(
    "Calibration Mode",
    value=False,
    help="Enable historical cycle replay (2020-2026) and model validation dashboards.",
)

if calibration_mode:
    st.sidebar.subheader("Calibration & Replay Settings")

    year = st.sidebar.selectbox(
        "Match Cycle Year",
        options=list(range(2026, 2019, -1)),
        index=0,
    )

    with open("data/match_statistics/match_statistics.json", "r", encoding="utf-8") as f:
        match_stats = json.load(f)
    year_stats = match_stats.get(str(year), {})
    if "participating_applicants" in year_stats:
        num_applicants = year_stats["participating_applicants"]
        st.sidebar.info(
            f"Using {year} actual participating applicants: {num_applicants}"
        )

        avg_applications_per_applicant = st.sidebar.number_input(
        "Avg Applications / Applicant",
        min_value=1.0,
        max_value=float(max_applications),
        value=default_cfg.avg_applications_per_applicant,
        step=0.1,
    )

    interviews_per_position = st.sidebar.slider(
        "Interviews Per Position",
        min_value=2.0,
        max_value=20.0,
        value=float(default_cfg.interviews_per_position),
        step=0.10,
    )

    interview_desirability_slope = st.sidebar.slider(
        "Interview Desirability Slope",
        min_value=0.00,
        max_value=1.00,
        value=float(default_cfg.interview_desirability_slope),
        step=0.05,
        help="Scales interviews per position up for high-desirability programs and down for low-desirability programs.",
    )

    max_interviews_per_applicant = st.sidebar.slider(
        "Max Interviews / Applicant",
        min_value=10,
        max_value=40,
        value=int(default_cfg.max_interviews_per_applicant),
        step=1,
    )

    program_rank_rate = st.sidebar.slider(
        "Program Rank Rate",
        min_value=0.50,
        max_value=1.00,
        value=float(default_cfg.program_rank_rate),
        step=0.01,
    )

    applicant_rank_rate = st.sidebar.slider(
        "Applicant Rank Rate",
        min_value=0.50,
        max_value=1.00,
        value=float(default_cfg.applicant_rank_rate),
        step=0.01,
        help="Average probability that a simulated applicant ranks a program they interviewed with.",
    )

    applicant_rank_rate_std = st.sidebar.slider(
        "Applicant Rank Rate Noise",
        min_value=0.00,
        max_value=0.25,
        value=float(default_cfg.applicant_rank_rate_std),
        step=0.01,
        help="Applicant-to-applicant variation in how picky they are after interviewing.",
    )

    phd_applicant_rate = st.sidebar.slider(
        "PhD Applicant Share",
        min_value=0.0,
        max_value=1.0,
        value=default_cfg.phd_applicant_rate,
        step=0.05,
    )

    application_distribution = st.sidebar.selectbox(
        "Application Distribution",
        options=("negative_binomial", "normal"),
        index=0,
    )

    application_dispersion = st.sidebar.slider(
        "Application Dispersion (Skewness)",
        min_value=0.50,
        max_value=10.00,
        value=float(default_cfg.application_dispersion),
        step=0.10,
        help="Lower values create a wider right tail (higher max applications); higher values tighten counts around the mean.",
    )

    default_desirability_std = st.sidebar.slider(
        "Program Desirability Noise",
        min_value=0.00,
        max_value=0.30,
        value=float(default_cfg.default_desirability_std),
        step=0.01,
        help="Trial-to-trial variation in perceived program desirability.",
    )

    screening_noise_std = st.sidebar.slider(
        "Screening Noise",
        min_value=0.0,
        max_value=1.0,
        value=default_cfg.screening_noise_std,
        step=0.05,
    )

    interview_noise_std = st.sidebar.slider(
        "Interview Count Noise",
        min_value=0.0,
        max_value=1.0,
        value=default_cfg.interview_noise_std,
        step=0.05,
    )

    ranking_noise_std = st.sidebar.slider(
        "Ranking Noise",
        min_value=0.0,
        max_value=1.0,
        value=default_cfg.ranking_noise_std,
        step=0.05,
    )

    program_weight_noise_std = st.sidebar.slider(
        "Faculty Weight Noise",
        min_value=0.00,
        max_value=0.25,
        value=float(default_cfg.program_weight_noise_std),
        step=0.01,
        help="Reviewer-to-reviewer noise in Research vs. Clinical weighting.",
    )

    preference_noise_range = st.sidebar.slider(
        "Applicant Preference Noise Range",
        min_value=0.0,
        max_value=1.0,
        value=(default_cfg.preference_noise_min, default_cfg.preference_noise_max),
        step=0.05,
    )

current_cfg = SimulationConfig()
current_cfg.year = year
current_cfg.applicant_strength = applicant_strength
current_cfg.use_two_factor_strength = use_two_factor_strength
current_cfg.research_strength = research_strength
current_cfg.clinical_strength = clinical_strength
current_cfg.num_applicants = num_applicants
current_cfg.avg_applications_per_applicant = avg_applications_per_applicant
current_cfg.interviews_per_position = interviews_per_position
current_cfg.program_rank_rate = program_rank_rate
current_cfg.phd_applicant_rate = phd_applicant_rate
current_cfg.screening_noise_std = screening_noise_std
current_cfg.interview_noise_std = interview_noise_std
current_cfg.ranking_noise_std = ranking_noise_std
current_cfg.preference_noise_min = preference_noise_range[0]
current_cfg.preference_noise_max = preference_noise_range[1]
current_cfg.application_distribution = application_distribution
current_cfg.trials = trials
current_cfg.max_interviews_per_applicant = max_interviews_per_applicant
current_cfg.application_dispersion = application_dispersion
current_cfg.default_desirability_std = default_desirability_std
current_cfg.program_weight_noise_std = program_weight_noise_std
current_cfg.interview_desirability_slope = interview_desirability_slope
current_cfg.applicant_rank_rate = applicant_rank_rate
current_cfg.applicant_rank_rate_std = applicant_rank_rate_std


if calibration_mode:
    tab_sim, tab_programs, tab_rank, tab_estimator, tab_calibration = st.tabs(
        (
            "Simulate Match",
            "Program Explorer & Tracker",
            "My Ranking List",
            "Strength Estimator",
            "Calibration & Validation",
        )
    )
else:
    tab_sim, tab_programs, tab_rank, tab_estimator = st.tabs(
        (
            "Simulate Match",
            "Program Explorer & Tracker",
            "My Ranking List",
            "Strength Estimator",
        )
    )
    tab_calibration = None

with tab_sim:
    render_simulation_runner_view(
        current_cfg=current_cfg,
        calibration_mode=calibration_mode,
        pool_matching_runs=pool_matching_runs,
    )

with tab_programs:
    render_program_explorer()

with tab_rank:
    render_preferences_editor()

with tab_estimator:
    render_strength_estimator()

if tab_calibration is not None:
    with tab_calibration:
        view = st.radio(
            "Validation View",
            options=(
                "Market Calibration",
                "Program Demand",
                "Historical Demand Validation",
                "Historical Distributions (2020-2026)",
                "Distribution Fit Analysis",
            ),
            horizontal=True,
        )

        st.divider()

        if view == "Market Calibration":
            render_calibration_dashboard()
        elif view == "Program Demand":
            render_program_demand_dashboard()
        elif view == "Historical Demand Validation":
            render_program_demand_validation_dashboard()
        elif view == "Historical Distributions (2020-2026)":
            render_historical_distribution_dashboard()
        elif view == "Distribution Fit Analysis":
            render_distribution_fit_dashboard()