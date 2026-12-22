"""
test_sweep_persistence_and_ui.py

Dedicated regression tests for:
1. Sidebar + Sweep Controls coexistence in user_preferences.json (ensuring sidebar saves never wipe sweep_settings)
2. Heatmap rendering both during active sweeps (on_select='ignore' to prevent fragment/full-rerun white-screen crash)
   and after completion (on_select='rerun' click-to-inspect).
"""

from unittest.mock import patch
import pandas as pd
import streamlit as st

from src.ui.programs.preferences_editor import load_preferences, save_preferences
from src.ui.sidebar_controls import render_sidebar_controls
from src.ui.simulation.strength_heatmap import render_strength_heatmap
from src.ui.simulation.sweep_controls import render_sweep_grid_controls


def test_sidebar_controls_do_not_wipe_saved_sweep_settings():
    """
    Regression test for bug where render_sidebar_controls() overwrote prefs['app_settings']
    and erased app_settings['sweep_settings'] on app restart.
    """
    prefs = load_preferences()
    prefs["app_settings"] = {
        "num_applicants": 441,
        "trials": 250,
        "sweep_settings": {
            "r_min": 0.45,
            "r_max": 0.55,
            "c_min": 0.20,
            "c_max": 0.30,
            "r_step": 0.05,
            "c_step": 0.05,
            "trials": 400,
        },
    }
    save_preferences(prefs)

    cfg, _, _ = render_sidebar_controls()
    after_sidebar = load_preferences()
    assert "sweep_settings" in after_sidebar["app_settings"]
    assert after_sidebar["app_settings"]["sweep_settings"]["trials"] == 400

    pairs, sweep_trials = render_sweep_grid_controls(cfg)
    assert sweep_trials == 400
    assert pairs[0] == (0.45, 0.20)
    assert pairs[-1] == (0.55, 0.30)


def test_heatmap_disables_plotly_rerun_during_active_sweep_and_enables_when_idle():
    """
    Regression test for blank white screen when clicking a heatmap box mid-sweep:
    on_select must be 'ignore' while active_sweep_job is running and 'rerun' once finished.
    """
    sweep_df = pd.DataFrame([
        {"Research": 0.80, "Clinical": 0.30, "Match Odds (%)": 72.0, "Avg Interviews": 7.5, "Avg Matched Rank": 2.1, "Total Trials": 100},
        {"Research": 0.50, "Clinical": 0.50, "Match Odds (%)": 45.0, "Avg Interviews": 4.5, "Avg Matched Rank": 2.8, "Total Trials": 100},
    ])

    st.session_state["active_sweep_job"] = {"done": False}
    with patch.object(st, "plotly_chart", return_value={}) as mock_chart:
        render_strength_heatmap(sweep_df)
        assert mock_chart.call_args.kwargs["on_select"] == "ignore"

    st.session_state.pop("active_sweep_job", None)
    fake_click = {"selection": {"points": [{"customdata": [0.50, 0.50]}]}}
    with patch.object(st, "plotly_chart", return_value=fake_click) as mock_chart:
        chosen = render_strength_heatmap(sweep_df)
        assert mock_chart.call_args.kwargs["on_select"] == "rerun"
        assert chosen == (0.50, 0.50)

def test_sweep_progress_fraction_is_strictly_linear_across_waves():
    """
    Verifies tasks_completed / total_tasks never reaches 1.0 early during Wave 1
    and hits 1.0 only when all waves finish.
    """
    from src.models.config import SimulationConfig
    from src.ui.simulation.sweep_view import _build_wave_tasks

    cfg = SimulationConfig(year=2027, num_applicants=35, condition_on_outcomes=False)
    grid_pairs = [(0.50, 0.30), (0.60, 0.30), (0.70, 0.30), (0.80, 0.30)]
    wave_sz, total_trials, n_waves = 20, 100, 5
    total_tasks = sum(
        len(_build_wave_tasks(cfg, grid_pairs, min(wave_sz, total_trials - w * wave_sz), {}))
        for w in range(n_waves)
    )
    tasks_per_wave = len(_build_wave_tasks(cfg, grid_pairs, wave_sz, {}))
    assert total_tasks == 5 * tasks_per_wave
    # After 1 full wave completes, progress must be exactly 20% (0.20), never 100%
    assert abs((tasks_per_wave / total_tasks) - 0.20) < 1e-9