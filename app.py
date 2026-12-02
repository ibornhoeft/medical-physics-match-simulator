"""
app.py

Medical Physics Residency Match Simulator
Streamlit frontend entrypoint.
"""

import streamlit as st

from src.simulation.version import get_version
from src.ui.calibration.calibration_dashboard import render_calibration_dashboard
from src.ui.calibration.distribution_fit_dashboard import render_distribution_fit_dashboard
from src.ui.calibration.historical_distribution_dashboard import render_historical_distribution_dashboard
from src.ui.programs.preferences_editor import render_preferences_editor
from src.ui.calibration.program_demand_dashboard import render_program_demand_dashboard
from src.ui.calibration.program_demand_validation_dashboard import render_program_demand_validation_dashboard
from src.ui.programs.explorer_view import render_program_explorer
from src.ui.sidebar_controls import render_sidebar_controls
from src.ui.simulation.runner_view import render_simulation_runner_view
from src.ui.programs.strength_estimator import render_strength_estimator

st.set_page_config(page_title="Medical Physics Match Simulator", layout="wide")
st.caption(
    f"Simulator Version {get_version()} · "
    "For informational and educational purposes only; simulation outputs do not constitute advising or admission guarantees."
)

current_cfg, calibration_mode, pool_matching_runs = render_sidebar_controls()

tab_names = [
    "Simulate Match",
    "Program Explorer & Tracker",
    "My Ranking List",
    "Strength Estimator",
]
if calibration_mode:
    tab_names.append("Calibration & Validation")

tabs = st.tabs(tab_names)

with tabs[0]:
    render_simulation_runner_view(
        current_cfg=current_cfg,
        calibration_mode=calibration_mode,
        pool_matching_runs=pool_matching_runs,
    )

with tabs[1]:
    render_program_explorer()

with tabs[2]:
    render_preferences_editor()

with tabs[3]:
    render_strength_estimator()

if calibration_mode:
    with tabs[4]:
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