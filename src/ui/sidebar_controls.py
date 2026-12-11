"""
sidebar_controls.py

Renders Streamlit sidebar simulation parameters and returns an updated SimulationConfig.
"""

import json
import streamlit as st

from src.data.program_repository import get_program_names
from src.models.config import SimulationConfig
from src.simulation.version import get_version
from src.ui.dev_mode import is_dev_mode


def render_sidebar_controls() -> tuple[SimulationConfig, bool, bool]:
    st.markdown(
        """
        <style>
        div[data-testid="stSidebarUserContent"] { padding-top: 0.75rem; padding-bottom: 0.5rem; }
        div[data-testid="stSidebarUserContent"] .stElementContainer { margin-bottom: -0.35rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    cfg = SimulationConfig()
    max_apps = max(1, len(get_program_names()))

    st.sidebar.subheader("Simulation Parameters")
    cfg.use_two_factor_strength = st.sidebar.checkbox(
        "Two-Factor Strength (Research vs. Clinical)",
        value=cfg.use_two_factor_strength,
    )

    if cfg.use_two_factor_strength:
        cfg.research_strength = st.sidebar.slider(
            "Research Strength", 0.10, 0.99,
            st.session_state.get("sidebar_research_strength", cfg.research_strength),
            0.05, key="sidebar_research_strength",
        )
        cfg.clinical_strength = st.sidebar.slider(
            "Clinical Strength", 0.05, 0.95,
            st.session_state.get("sidebar_clinical_strength", cfg.clinical_strength),
            0.05, key="sidebar_clinical_strength",
        )
        cfg.applicant_strength = round(0.5 * (cfg.research_strength + cfg.clinical_strength), 2)
    else:
        cfg.applicant_strength = st.sidebar.slider("Applicant Strength", 0.20, 0.95, cfg.applicant_strength, 0.05)
        cfg.research_strength = cfg.clinical_strength = cfg.applicant_strength

    c_app, c_tri = st.sidebar.columns(2)
    cfg.num_applicants = c_app.number_input("Applicants", 100, 1000, cfg.num_applicants, 1)
    cfg.trials = c_tri.number_input("Trials", 10, 10000, 250, 10)
    pool_runs = st.sidebar.checkbox("Pool with matching SQLite runs", value=True)
    cfg.condition_on_outcomes = st.sidebar.checkbox(
        "Condition on Observed Outcomes",
        value=cfg.condition_on_outcomes,
        help="Locks in confirmed Match invites and excludes Rejected/Ghosted programs without deleting them from your ROL.",
    )

    cal_mode = False
    if is_dev_mode():
        st.sidebar.divider()
        cal_mode = st.sidebar.checkbox("Calibration Mode", value=False)

    if cal_mode:
        st.sidebar.subheader("Calibration & Replay Settings")
        cfg.year = st.sidebar.selectbox("Match Cycle Year", options=list(range(2026, 2019, -1)), index=0)
        with open("data/match_statistics/match_statistics.json", "r", encoding="utf-8") as f:
            year_stats = json.load(f).get(str(cfg.year), {})
        if "participating_applicants" in year_stats:
            cfg.num_applicants = year_stats["participating_applicants"]
            st.sidebar.info(f"Using {cfg.year} actual participating applicants: {cfg.num_applicants}")

        cfg.avg_applications_per_applicant = st.sidebar.number_input("Avg Applications / Applicant", 1.0, float(max_apps), cfg.avg_applications_per_applicant, 0.1)
        cfg.interviews_per_position = st.sidebar.slider("Interviews Per Position", 2.0, 20.0, float(cfg.interviews_per_position), 0.10)
        cfg.interview_desirability_slope = st.sidebar.slider("Interview Desirability Slope", 0.00, 1.00, float(cfg.interview_desirability_slope), 0.05)
        cfg.max_interviews_per_applicant = st.sidebar.slider("Max Interviews / Applicant", 10, 40, int(cfg.max_interviews_per_applicant), 1)
        cfg.program_rank_rate = st.sidebar.slider("Program Rank Rate", 0.50, 1.00, float(cfg.program_rank_rate), 0.01)
        cfg.applicant_rank_rate = st.sidebar.slider("Applicant Rank Rate", 0.50, 1.00, float(cfg.applicant_rank_rate), 0.01)
        cfg.applicant_rank_rate_std = st.sidebar.slider("Applicant Rank Rate Noise", 0.00, 0.25, float(cfg.applicant_rank_rate_std), 0.01)
        cfg.phd_applicant_rate = st.sidebar.slider("PhD Applicant Share", 0.0, 1.0, cfg.phd_applicant_rate, 0.05)
        cfg.application_distribution = st.sidebar.selectbox("Application Distribution", ("negative_binomial", "normal"), index=0)
        cfg.application_dispersion = st.sidebar.slider("Application Dispersion (Skewness)", 0.50, 10.00, float(cfg.application_dispersion), 0.10)
        cfg.default_desirability_std = st.sidebar.slider("Program Desirability Noise", 0.00, 0.30, float(cfg.default_desirability_std), 0.01)
        cfg.screening_noise_std = st.sidebar.slider("Screening Noise", 0.0, 1.0, cfg.screening_noise_std, 0.05)
        cfg.interview_noise_std = st.sidebar.slider("Interview Count Noise", 0.0, 1.0, cfg.interview_noise_std, 0.05)
        cfg.ranking_noise_std = st.sidebar.slider("Ranking Noise", 0.0, 1.0, cfg.ranking_noise_std, 0.05)
        cfg.program_weight_noise_std = st.sidebar.slider("Faculty Weight Noise", 0.00, 0.25, float(cfg.program_weight_noise_std), 0.01)
        p_min, p_max = st.sidebar.slider("Applicant Preference Noise Range", 0.0, 1.0, (cfg.preference_noise_min, cfg.preference_noise_max), 0.05)
        cfg.preference_noise_min, cfg.preference_noise_max = p_min, p_max

    # render_theme_toggle()
    st.sidebar.caption(f"MedPhys Match Simulator · v{get_version()}")
    st.sidebar.link_button("☕ Support This Project", "https://ko-fi.com", width='stretch')

    with st.sidebar.expander("📄 Methodology & Citation", expanded=False):
        st.markdown(
            "📄 **[Zenodo Preprint](https://doi.org/10.5281/zenodo.24956645)**  \n"
            "💾 **[Zenodo Archive](https://doi.org/10.5281/zenodo.24755159)**"
        )
        st.code(
            """@article{bornhoeft2026medphys,
  author  = {Bornhoeft, Ian},
  title   = {Phase Transitions, Capacity Elasticity, and Holistic Weighting in the Medical Physics Residency Match: A Calibrated Monte Carlo Study},
  journal = {arXiv preprint arXiv:2612.XXXXX},
  year    = {2026}
}""",
            language="bibtex",
        )

    return cfg, cal_mode, pool_runs

def render_theme_toggle() -> None:
    dark_mode = st.sidebar.toggle("Dark Mode", value=True, key="ui_dark_mode_toggle")
    if not dark_mode:
        st.markdown(
            """
            <style>
            :root {
                --primary-color: #14B8A6;
                --background-color: #FFFFFF;
                --secondary-background-color: #F1F5F9;
                --text-color: #0F172A;
            }
            .stApp { background-color: #FFFFFF; color: #0F172A; }
            section[data-testid="stSidebar"] { background-color: #F1F5F9; color: #0F172A; }
            </style>
            """,
            unsafe_allow_html=True,
        )