"""
app.py

Medical Physics Residency Match Simulator — Streamlit frontend entrypoint.
"""

import streamlit as st
import logging

from src.simulation.version import get_version
from src.ui.calibration.calibration_dashboard import render_calibration_dashboard
from src.ui.calibration.distribution_fit_dashboard import render_distribution_fit_dashboard
from src.ui.calibration.historical_distribution_dashboard import render_historical_distribution_dashboard
from src.ui.calibration.program_demand_dashboard import render_program_demand_dashboard
from src.ui.calibration.program_demand_validation_dashboard import render_program_demand_validation_dashboard
from src.ui.programs.explorer_view import render_program_explorer
from src.ui.programs.preferences_editor import render_preferences_editor
from src.ui.programs.strength_estimator import render_strength_estimator
from src.ui.sidebar_controls import render_sidebar_controls
from src.ui.simulation.runner_view import render_simulation_runner_view
from src.ui.simulation.sweep_view import render_strength_sweep_tab
from src.ui.guide_expander import render_guide_expander
from src.ui.calibration.runtime_benchmark_view import render_runtime_benchmark_view

logging.getLogger("streamlit.runtime.scriptrunner_utils.script_run_context").setLevel(logging.ERROR)

st.set_page_config(page_title="Medical Physics Match Simulator", layout="wide")
st.caption(
    f"Simulator Version {get_version()} · "
    "This is for informational and educational purposes only; simulation outputs do not constitute advising or admission guarantees."
)
render_guide_expander()

current_cfg, calibration_mode, pool_matching_runs = render_sidebar_controls()

tab_names = [
    "Simulate Match",
    "Strength Sweep",
    "Program Explorer & Tracker",
    "My Rank Order List",
    "Strength Estimator",
]
if calibration_mode:
    tab_names.append("Calibration & Validation")

tabs = dict(zip(tab_names, st.tabs(tab_names)))

with tabs["Simulate Match"]:
    render_simulation_runner_view(
        current_cfg=current_cfg,
        calibration_mode=calibration_mode,
        pool_matching_runs=pool_matching_runs,
    )

with tabs["Strength Sweep"]:
    render_strength_sweep_tab(current_cfg=current_cfg, pool_matching_runs=pool_matching_runs)

with tabs["Program Explorer & Tracker"]:
    render_program_explorer()

with tabs["My Rank Order List"]:
    render_preferences_editor(current_cfg=current_cfg)

with tabs["Strength Estimator"]:
    render_strength_estimator()

if "Calibration & Validation" in tabs:
    with tabs["Calibration & Validation"]:
        view = st.radio(
            "Validation View",
            options=(
                "Market Calibration",
                "Program Demand",
                "Historical Demand Validation",
                "Historical Distributions (2020-2026)",
                "Distribution Fit Analysis",
                "Runtime Benchmarks",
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
        elif view == "Runtime Benchmarks":
            render_runtime_benchmark_view()