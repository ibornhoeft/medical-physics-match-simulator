"""
test_sweep_and_app_e2e.py

Regression tests for:
1. Heatmap click selection & sweep drilldown rendering
2. SQLite run pooling & outcome-change isolation
3. Multiprocessing wave chunk merging & importlib.reload picklability
4. End-to-end headless Streamlit AppTest boot and multi-wave sweep execution
"""

import importlib
from pathlib import Path
import pickle
from unittest.mock import patch

import pandas as pd
import streamlit as st
from streamlit.testing.v1 import AppTest

from src.data.database import load_pooled_results, save_simulation_run
from src.data.program_loader import load_programs
from src.models.config import SimulationConfig
from src.simulation.version import get_version
from src.ui.programs.preferences_editor import save_preferences
from src.ui.simulation.strength_heatmap import render_strength_heatmap
from src.ui.simulation.sweep_drilldown import render_sweep_results_and_drilldown
from src.ui.simulation.sweep_engine import finalize_sweep_cell, find_all_cached_sweep_points, point_config
from src.ui.simulation.sweep_view import _build_wave_tasks, _execute_wave_tasks, _get_warm_worker_pool


def _sample_prefs(program_ids: list[int]) -> dict:
    return {
        "name": "SweepTester",
        "ranking": list(program_ids),
        "tier1_cutoff": min(3, len(program_ids)),
        "tier2_cutoff": min(6, len(program_ids)),
        "interested_programs": list(program_ids),
        "applied_programs": list(program_ids),
        "program_statuses": {str(pid): "Ranked" for pid in program_ids},
        "interview_outcomes": {str(pid): "Pending" for pid in program_ids},
        "program_weight_overrides": {},
        "app_settings": {
            "num_applicants": 100,
            "condition_on_outcomes": True,
            "sweep_settings": {
                "r_min": 0.70, "r_max": 0.75, "c_min": 0.25, "c_max": 0.30,
                "r_step": 0.05, "c_step": 0.05, "trials": 50,
            },
        },
    }


def test_heatmap_click_and_drilldown_rendering():
    progs = load_programs(year=2027, match_only=True)
    pids = [p.program_id for p in list(progs.values())[:3]]
    prefs = _sample_prefs(pids)
    prefs["interview_outcomes"][str(pids[0])] = "Invited"

    sweep_df = pd.DataFrame([
        {"Research": 0.80, "Clinical": 0.30, "Match Odds (%)": 75.0, "Avg Interviews": 7.0, "Avg Matched Rank": 1.8, "Total Trials": 50},
        {"Research": 0.50, "Clinical": 0.50, "Match Odds (%)": 45.0, "Avg Interviews": 4.5, "Avg Matched Rank": 2.5, "Total Trials": 50},
    ])
    cell_results = {
        (0.80, 0.30): {
            "trials": 50, "year": 2027, "matches": 38, "match_probability": 0.76,
            "average_interviews": 7.0, "average_matched_rank": 1.8,
            "matched_programs": {pids[0]: 25, pids[1]: 13},
            "interviewed_programs": {pids[0]: 45, pids[1]: 35},
            "matched_ranks_list": [1] * 25 + [2] * 13,
        },
        (0.50, 0.50): {
            "trials": 50, "year": 2027, "matches": 22, "match_probability": 0.44,
            "average_interviews": 4.5, "average_matched_rank": 2.5,
            "matched_programs": {pids[0]: 12, pids[1]: 10},
            "interviewed_programs": {pids[0]: 30, pids[1]: 25},
            "matched_ranks_list": [2] * 12 + [3] * 10,
        },
    }

    st.session_state["selected_sweep_cell"] = (0.80, 0.30)
    fake_click = {"selection": {"points": [{"customdata": [0.50, 0.50]}]}}
    with patch.object(st, "plotly_chart", return_value=fake_click):
        chosen = render_strength_heatmap(sweep_df, is_live=True, live_step=2)
    assert chosen == (0.50, 0.50)

    with patch("src.ui.simulation.sweep_drilldown.render_simulation_results") as mock_render_res:
        render_sweep_results_and_drilldown(sweep_df, cell_results, prefs)
        assert mock_render_res.call_count == 2
        keys_used = [call.kwargs.get("key_prefix") for call in mock_render_res.call_args_list]
        assert "sweep_weighted_overall" in keys_used and "sweep_drilldown" in keys_used


def test_sqlite_pooling_and_wave_subchunk_merging():
    progs = load_programs(year=2027, match_only=True)
    pids = [p.program_id for p in list(progs.values())[:4]]
    prefs = _sample_prefs(pids)
    cfg = SimulationConfig(year=2027, num_applicants=100, condition_on_outcomes=True)
    grid_pairs = [(0.55, 0.35), (0.80, 0.65)]
    app_ver = get_version()

    for _ in range(2):
        tasks = _build_wave_tasks(cfg, grid_pairs, 20, prefs)
        wave_raw = _execute_wave_tasks(tasks, app_ver)
        for r_val, c_val in grid_pairs:
            finalize_sweep_cell(cfg, r_val, c_val, wave_raw[(r_val, c_val)], prefs, True)

    cached = find_all_cached_sweep_points(cfg, prefs)
    for rc in grid_pairs:
        assert rc in cached and cached[rc]["trials"] == 40

    updated_prefs = {**prefs, "interview_outcomes": {**prefs["interview_outcomes"], str(pids[0]): "Rejected"}}
    assert (0.55, 0.35) not in find_all_cached_sweep_points(cfg, updated_prefs)


def test_worker_tasks_remain_picklable_after_importlib_reload():
    mod_sweep = importlib.reload(importlib.import_module("src.ui.simulation.sweep_engine"))
    assert pickle.loads(pickle.dumps(mod_sweep.run_wave_batch_task)) is mod_sweep.run_wave_batch_task

    mod_wi = importlib.reload(importlib.import_module("src.ui.programs.rol_whatif_engine"))
    assert pickle.loads(pickle.dumps(mod_wi.run_paired_batch_task)) is mod_wi.run_paired_batch_task
    _get_warm_worker_pool.clear()


def test_app_boots_and_sweep_displays_wave0_pooled_results_immediately():
    progs = load_programs(year=2027, match_only=True)
    pids = [p.program_id for p in list(progs.values())[:4]]
    prefs = _sample_prefs(pids)
    save_preferences(prefs)

    cfg = SimulationConfig(year=2027, num_applicants=100, condition_on_outcomes=True)
    for r_val in (0.70, 0.75):
        for c_val in (0.25, 0.30):
            pt_cfg = point_config(cfg, r_val, c_val, 25)
            save_simulation_run(
                pt_cfg, prefs,
                {
                    "trials": 25, "year": 2027, "strength": pt_cfg.applicant_strength,
                    "matches": 15, "match_probability": 0.60, "average_interviews": 6.0,
                    "average_matched_rank": 2.0, "matched_programs": {pids[0]: 15},
                    "interviewed_programs": {pids[0]: 20}, "matched_ranks_list": [2] * 15,
                    "runtime": 0.05, "calibration_mode": False,
                },
            )

    app_path = Path(__file__).resolve().parents[1] / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=60)
    at.run()
    assert not at.exception, f"App crashed on boot: {at.exception}"
    assert "sweep_df" in at.session_state and len(at.session_state["sweep_df"]) >= 4

    at.button(key="run_sweep_btn").click().run()
    assert not at.exception, f"Sweep execution crashed: {at.exception}"
    assert (at.session_state["sweep_df"]["Total Trials"] >= 75).all()