"""
sidebar_controls.py

Renders persistent Streamlit sidebar simulation parameters and returns SimulationConfig.
"""

import json
import streamlit as st

from src.data.program_repository import get_program_names
from src.models.config import SimulationConfig
from src.simulation.version import get_version
from src.ui.dev_mode import is_dev_mode
from src.ui.programs.preferences_editor import load_preferences, save_preferences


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

    prefs = load_preferences()
    saved = prefs.get("app_settings", {})
    cfg = SimulationConfig()
    max_apps = max(1, len(get_program_names()))

    st.sidebar.subheader("Simulation Parameters")
    cfg.use_two_factor_strength = st.sidebar.checkbox(
        "Two-Factor Strength (Research vs. Clinical)",
        value=bool(saved.get("use_two_factor_strength", cfg.use_two_factor_strength)),
    )

    if cfg.use_two_factor_strength:
        r_init = float(st.session_state.get("sidebar_research_strength", saved.get("research_strength", cfg.research_strength)))
        c_init = float(st.session_state.get("sidebar_clinical_strength", saved.get("clinical_strength", cfg.clinical_strength)))
        cfg.research_strength = st.sidebar.slider("Research Strength", 0.10, 0.99, r_init, 0.05, key="sidebar_research_strength")
        cfg.clinical_strength = st.sidebar.slider("Clinical Strength", 0.05, 0.95, c_init, 0.05, key="sidebar_clinical_strength")
        cfg.applicant_strength = round(0.5 * (cfg.research_strength + cfg.clinical_strength), 2)
    else:
        a_init = float(saved.get("applicant_strength", cfg.applicant_strength))
        cfg.applicant_strength = st.sidebar.slider("Applicant Strength", 0.20, 0.95, a_init, 0.05)
        cfg.research_strength = cfg.clinical_strength = cfg.applicant_strength

    c_app, c_tri = st.sidebar.columns(2)
    cfg.num_applicants = int(c_app.number_input("Applicants", 100, 1000, int(saved.get("num_applicants", cfg.num_applicants)), 1))
    cfg.trials = int(c_tri.number_input("Trials", 10, 10000, int(saved.get("trials", 250)), 10))
    pool_runs = st.sidebar.checkbox("Pool with matching SQLite runs", value=bool(saved.get("pool_runs", True)))
    cfg.condition_on_outcomes = st.sidebar.checkbox(
        "Condition on Observed Outcomes",
        value=bool(saved.get("condition_on_outcomes", cfg.condition_on_outcomes)),
        help="Locks in confirmed Match invites and excludes Rejected/Ghosted programs without deleting them from your ROL.",
    )

    # In sidebar_controls.py, right after condition_on_outcomes:
    if st.sidebar.button("⏹ Stop Running Simulation", width="stretch", key="global_stop_sim_btn"):
        st.session_state["sim_stopped"] = True

    merged_saved = {
        **dict(saved),
        "use_two_factor_strength": cfg.use_two_factor_strength,
        "applicant_strength": cfg.applicant_strength,
        "research_strength": cfg.research_strength,
        "clinical_strength": cfg.clinical_strength,
        "num_applicants": cfg.num_applicants,
        "trials": cfg.trials,
        "pool_runs": pool_runs,
        "condition_on_outcomes": cfg.condition_on_outcomes,
    }
    if merged_saved != saved:
        prefs["app_settings"] = merged_saved
        save_preferences(prefs)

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

    st.sidebar.caption(f"MedPhys Match Simulator · v{get_version()}")
    st.sidebar.link_button("☕ Support This Project", "https://ko-fi.com", width="stretch")

    with st.sidebar.expander("📄 Methodology & Citation", expanded=False):
        st.markdown(
            "📄 **[Zenodo Preprint](https://doi.org)**  \n"
            "💾 **[Zenodo Archive](https://doi.org)**"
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