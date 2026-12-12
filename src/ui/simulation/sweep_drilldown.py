"""
sweep_drilldown.py

Renders the 2D/1D sweep results display and click-to-inspect single-cell drill-down.
"""

import pandas as pd
import streamlit as st
from src.ui.simulation.results_view import render_simulation_results
from src.ui.simulation.strength_heatmap import render_strength_heatmap

def render_sweep_results_and_drilldown(df: pd.DataFrame, cell_results: dict, prefs: dict) -> None:
    job = st.session_state.get("active_sweep_job")
    if df["Research"].nunique() > 1 and df["Clinical"].nunique() > 1:
        selected_cell = render_strength_heatmap(df, is_live=bool(job), live_step=job["wave"] if job else 0)
    else:
        st.line_chart(df.set_index("Profile")["Match Odds (%)"])
        st.dataframe(df, width="stretch", hide_index=True)
        selected_cell = st.session_state.get("selected_sweep_cell")

    if not cell_results:
        return

    cells = list(cell_results.keys())
    default_idx = cells.index(selected_cell) if selected_cell in cells else 0
    ic1, ic2 = st.columns([3, 1])
    chosen = ic1.selectbox(
        "Inspect Detailed Funnel & Map for Strength Point (or click a matrix cell above)",
        options=cells, index=default_idx,
        format_func=lambda rc: f"Research = {rc[0]:.2f}, Clinical = {rc[1]:.2f}",
        key="sweep_inspect_selectbox",
    )
    if ic2.button("Close Drill-Down", key="close_sweep_drilldown"):
        st.session_state.pop("selected_sweep_cell", None)
        st.rerun()
    if chosen in cell_results:
        st.markdown(f"#### Detailed Breakdown for Research = {chosen[0]:.2f}, Clinical = {chosen[1]:.2f}")
        render_simulation_results(cell_results[chosen], prefs, key_prefix="sweep_drilldown")