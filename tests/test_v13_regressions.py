"""
test_v13_regressions.py

Regression tests protecting v1.3.x features:
1. Paired Common Random Numbers proposal-index reset (run_paired_simulation)
2. Bayesian posterior-weighted sweep snapshot schema (results_view compatibility)
3. Reverse-engineered program research weight inference (infer_program_research_weights)
4. Dynamic pyproject.toml version lookup (get_version)
5. Strength sweep heatmap vertical axis orientation
"""

import random
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd

from unittest.mock import patch
import streamlit as st
from streamlit.testing.v1 import AppTest



from src.data.database import compute_config_hash, load_pooled_results, save_simulation_run
from src.ui.simulation.strength_heatmap import render_strength_heatmap
from src.ui.simulation.sweep_drilldown import render_sweep_results_and_drilldown
from src.ui.simulation.sweep_engine import find_all_cached_sweep_points, finalize_sweep_cell
from src.analysis.bayesian_strength import (
    build_posterior_weighted_snapshot,
    compute_posterior_weighted_sweep,
    infer_program_research_weights,
    run_bayesian_strength_grid,
)
from src.data.program_loader import load_programs
from src.models.config import SimulationConfig
from src.simulation.simulation import run_paired_simulation
from src.simulation.version import get_version
from src.ui.programs.rol_whatif_engine import (
    build_comparison_snapshot,
    make_empty_acc,
    run_paired_batch_task,
)


def _sample_prefs(program_ids: list[int]) -> dict:
    return {
        "name": "RegressionTester",
        "ranking": list(program_ids),
        "tier1_cutoff": min(3, len(program_ids)),
        "tier2_cutoff": min(6, len(program_ids)),
        "interested_programs": list(program_ids),
        "applied_programs": list(program_ids),
        "program_statuses": {str(pid): "Ranked" for pid in program_ids},
        "interview_outcomes": {str(pid): "Pending" for pid in program_ids},
        "program_weight_overrides": {},
    }


def test_paired_simulation_resets_proposal_index_and_preserves_top_rank():
    """
    Regression test for v1.3.1 bug where Applicant.current_proposal_index was not reset
    between Run A and Run B, causing #1 in What-If to get 0% matches.
    """
    progs = load_programs(year=2027, match_only=True)
    pids = [p.program_id for p in list(progs.values())[:10]]
    base_prefs = _sample_prefs(pids[:8])
    identical_wi = _sample_prefs(pids[:8])
    extended_wi = _sample_prefs(pids[:8] + [pids[8], pids[9]])

    cfg = SimulationConfig(
        year=2027,
        use_two_factor_strength=True,
        research_strength=0.90,
        clinical_strength=0.85,
        condition_on_outcomes=False,
    )

    # 1. Identical ROLs must produce 100% identical paired outcomes on every seed
    for seed in range(15):
        random.seed(seed)
        np.random.seed(seed)
        ra, rb = run_paired_simulation(cfg, base_prefs, identical_wi)
        assert ra["matched"] == rb["matched"]
        assert ra["matched_program"] == rb["matched_program"]
        assert ra["matched_rank"] == rb["matched_rank"]

    # 2. Appending extra programs at the bottom must not wipe out #1 match rate
    top_pid = pids[0]
    base_top_matches = 0
    wi_top_matches = 0
    for seed in range(40):
        random.seed(100 + seed)
        np.random.seed(100 + seed)
        ra, rb = run_paired_simulation(cfg, base_prefs, extended_wi)
        if ra["matched_program"] == top_pid:
            base_top_matches += 1
        if rb["matched_program"] == top_pid:
            wi_top_matches += 1

    assert base_top_matches > 0, "Expected at least one #1 match for high-strength profile"
    assert wi_top_matches > 0, "What-If #1 match rate collapsed to 0 (proposal index leak)"


def test_paired_batch_task_and_snapshot_deltas():
    """Verifies multi-core batch worker produces zero deltas for identical ROLs."""
    progs = load_programs(year=2027, match_only=True)
    pids = [p.program_id for p in list(progs.values())[:6]]
    base_prefs = _sample_prefs(pids)
    wi_prefs = _sample_prefs(pids)
    cfg = SimulationConfig(year=2027, condition_on_outcomes=False)

    acc_a, acc_b = run_paired_batch_task((cfg, base_prefs, wi_prefs, 20))
    snap = build_comparison_snapshot(acc_a, base_prefs, acc_b, wi_prefs)

    assert snap["base_m"]["trials"] == 20
    assert snap["wi_m"]["trials"] == 20
    assert (snap["delta_df"]["Paired Delta %"] == 0.0).all()


def test_posterior_weighted_snapshot_contains_results_view_keys():
    """
    Regression test for KeyError: 'match_probability' and 'matched_ranks_list'
    and 0% program probabilities in the overall weighted sweep funnel/map.
    """
    progs = load_programs(year=2027, match_only=True)
    sample_progs = list(progs.values())[:4]
    name_to_prog = {p.name: p for p in sample_progs}
    cfg = SimulationConfig(year=2027)

    outcomes_df = pd.DataFrame([
        {
            "_pid": sample_progs[0].program_id,
            "Program": sample_progs[0].name,
            "Outcome": "Invited",
            "Interviews / Slot": 12.5,
            "Est. Apps": 40,
        }
    ])
    post_res = run_bayesian_strength_grid(outcomes_df, name_to_prog, cfg, use_flat_prior=True)

    pid0, pid1 = sample_progs[0].program_id, sample_progs[1].program_id
    cell_results = {
        (0.80, 0.30): {
            "trials": 100,
            "year": 2027,
            "matches": 80,
            "match_probability": 0.80,
            "average_interviews": 8.0,
            "average_matched_rank": 2.0,
            "matched_programs": {pid0: 50, pid1: 30},
            "interviewed_programs": {pid0: 85, pid1: 70},
            "matched_ranks_list": [1] * 50 + [2] * 30,
        },
        (0.40, 0.30): {
            "trials": 100,
            "year": 2027,
            "matches": 20,
            "match_probability": 0.20,
            "average_interviews": 2.0,
            "average_matched_rank": 4.0,
            "matched_programs": {pid0: 10, pid1: 10},
            "interviewed_programs": {pid0: 25, pid1: 20},
            "matched_ranks_list": [4] * 20,
        },
    }

    sweep_df = pd.DataFrame([
        {"Research": 0.80, "Clinical": 0.30, "Match Odds (%)": 80.0, "Avg Interviews": 8.0, "Avg Matched Rank": 2.0},
        {"Research": 0.40, "Clinical": 0.30, "Match Odds (%)": 20.0, "Avg Interviews": 2.0, "Avg Matched Rank": 4.0},
    ])

    w_stats = compute_posterior_weighted_sweep(sweep_df, post_res)
    assert w_stats is not None
    assert 20.0 <= w_stats["weighted_match_odds"] <= 80.0

    snap = build_posterior_weighted_snapshot(cell_results, post_res)
    assert snap is not None
    for required_key in (
        "trials",
        "matches",
        "match_probability",
        "average_interviews",
        "average_matched_rank",
        "matched_programs",
        "interviewed_programs",
        "matched_ranks_list",
    ):
        assert required_key in snap
    assert snap["matched_programs"][pid0] > 0
    assert len(snap["matched_ranks_list"]) > 0


def test_reverse_engineered_program_weight_inference_direction():
    """
    For a research-heavy applicant (R=0.90, C=0.15), an Invite should shift a program's
    inferred research weight upward, while a Rejection should shift it downward.
    """
    progs = load_programs(year=2027, match_only=True)
    prog = next(iter(progs.values()))
    name_to_prog = {prog.name: prog}
    cfg = SimulationConfig(year=2027)

    # Strong research-biased prior for applicant
    dummy_df = pd.DataFrame([
        {"_pid": prog.program_id, "Program": prog.name, "Outcome": "Invited", "Interviews / Slot": 12.5, "Est. Apps": 45}
    ])
    post_res = run_bayesian_strength_grid(
        dummy_df, name_to_prog, cfg,
        use_flat_prior=False, r_prior_mean=0.90, r_prior_std=0.05, c_prior_mean=0.15, c_prior_std=0.05,
    )

    inv_w = infer_program_research_weights(dummy_df, name_to_prog, cfg, post_res).iloc[0]
    rej_df = dummy_df.assign(Outcome="Rejected")
    rej_w = infer_program_research_weights(rej_df, name_to_prog, cfg, post_res).iloc[0]

    assert inv_w["Inferred Wt"] > inv_w["Default Wt"]
    assert rej_w["Inferred Wt"] < rej_w["Default Wt"]


def test_get_version_matches_pyproject_toml():
    """Ensures version lookup is dynamically sourced from pyproject.toml."""
    with Path("pyproject.toml").open("rb") as f:
        expected = tomllib.load(f)["project"]["version"]
    assert get_version() == expected


def test_heatmap_click_selection_updates_selected_sweep_cell_during_live_sweep():
    """
    Simulates a Plotly cell click payload during an active sweep (is_live=True) and verifies
    render_strength_heatmap updates st.session_state['selected_sweep_cell'] to the clicked (R, C).
    """
    sweep_df = pd.DataFrame([
        {"Research": 0.80, "Clinical": 0.30, "Match Odds (%)": 72.0, "Avg Interviews": 7.5, "Avg Matched Rank": 2.1, "Total Trials": 100},
        {"Research": 0.80, "Clinical": 0.70, "Match Odds (%)": 88.0, "Avg Interviews": 9.2, "Avg Matched Rank": 1.6, "Total Trials": 100},
        {"Research": 0.40, "Clinical": 0.30, "Match Odds (%)": 25.0, "Avg Interviews": 2.8, "Avg Matched Rank": 4.0, "Total Trials": 100},
        {"Research": 0.40, "Clinical": 0.70, "Match Odds (%)": 54.0, "Avg Interviews": 5.1, "Avg Matched Rank": 2.9, "Total Trials": 100},
    ])

    st.session_state["selected_sweep_cell"] = (0.80, 0.30)
    fake_plotly_selection = {"selection": {"points": [{"customdata": [0.40, 0.70]}]}}

    with patch.object(st, "plotly_chart", return_value=fake_plotly_selection):
        chosen = render_strength_heatmap(sweep_df, is_live=True, live_step=2)

    assert chosen == (0.40, 0.70)
    assert st.session_state["selected_sweep_cell"] == (0.40, 0.70)


def test_sweep_drilldown_renders_sticky_weighted_expander_and_cell_breakdown():
    """
    Verifies render_sweep_results_and_drilldown renders the collapsible Bayesian posterior-weighted
    overall funnel/map and displays the selected cell's detailed breakdown.
    """
    progs = load_programs(year=2027, match_only=True)
    sample_progs = list(progs.values())[:3]
    pids = [p.program_id for p in sample_progs]
    prefs = _sample_prefs(pids)
    prefs["interview_outcomes"][str(pids[0])] = "Invited"

    sweep_df = pd.DataFrame([
        {"Research": 0.80, "Clinical": 0.30, "Match Odds (%)": 75.0, "Avg Interviews": 7.0, "Avg Matched Rank": 1.8, "Total Trials": 50},
        {"Research": 0.50, "Clinical": 0.50, "Match Odds (%)": 45.0, "Avg Interviews": 4.5, "Avg Matched Rank": 2.5, "Total Trials": 50},
    ])
    cell_results = {
        (0.80, 0.30): {
            "trials": 50,
            "year": 2027,
            "matches": 38,
            "match_probability": 0.76,
            "average_interviews": 7.0,
            "average_matched_rank": 1.8,
            "matched_programs": {pids[0]: 25, pids[1]: 13},
            "interviewed_programs": {pids[0]: 45, pids[1]: 35},
            "matched_ranks_list": [1] * 25 + [2] * 13,
        },
        (0.50, 0.50): {
            "trials": 50,
            "year": 2027,
            "matches": 22,
            "match_probability": 0.44,
            "average_interviews": 4.5,
            "average_matched_rank": 2.5,
            "matched_programs": {pids[0]: 12, pids[1]: 10},
            "interviewed_programs": {pids[0]: 30, pids[1]: 25},
            "matched_ranks_list": [2] * 12 + [3] * 10,
        },
    }

    st.session_state["selected_sweep_cell"] = (0.50, 0.50)
    with patch("src.ui.simulation.sweep_drilldown.render_simulation_results") as mock_render_res:
        render_sweep_results_and_drilldown(sweep_df, cell_results, prefs)
        assert mock_render_res.call_count == 2
        keys_used = [call.kwargs.get("key_prefix") for call in mock_render_res.call_args_list]
        assert "sweep_weighted_overall" in keys_used
        assert "sweep_drilldown" in keys_used


def test_sqlite_pooling_accumulates_and_isolates_outcome_changes():
    """
    Verifies SQLite run pooling combines matching runs immediately for Wave 0 / Simulate Match,
    and isolates runs when interview outcomes change.
    """
    progs = load_programs(year=2027, match_only=True)
    pids = [p.program_id for p in list(progs.values())[:5]]
    prefs = _sample_prefs(pids)
    cfg = SimulationConfig(year=2027, research_strength=0.75, clinical_strength=0.40, condition_on_outcomes=True)

    run1 = {
        "trials": 50,
        "year": 2027,
        "matches": 30,
        "match_probability": 0.60,
        "average_interviews": 6.0,
        "average_matched_rank": 2.0,
        "matched_programs": {pids[0]: 20, pids[1]: 10},
        "interviewed_programs": {pids[0]: 40, pids[1]: 30},
        "matched_ranks_list": [1] * 20 + [2] * 10,
    }
    pooled1 = finalize_sweep_cell(cfg, 0.75, 0.40, run1, prefs, True)
    assert pooled1["trials"] == 50

    pooled2 = finalize_sweep_cell(cfg, 0.75, 0.40, run1, prefs, True)
    assert pooled2["trials"] == 100
    assert pooled2["matches"] == 60

    cached = find_all_cached_sweep_points(cfg, prefs)
    assert (0.75, 0.40) in cached
    assert cached[(0.75, 0.40)]["trials"] == 100

    updated_prefs = {**prefs, "interview_outcomes": {**prefs["interview_outcomes"], str(pids[0]): "Rejected"}}
    cached_after_rej = find_all_cached_sweep_points(cfg, updated_prefs)
    assert (0.75, 0.40) not in cached_after_rej


def test_app_boots_and_sweep_displays_wave0_pooled_results_immediately():
    """
    End-to-end Streamlit AppTest verifying the app boots without errors and
    clicking 'Run Strength Sweep' immediately populates Wave 0 pooled data.
    """
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=20)
    at.run()
    assert not at.exception

    run_sweep_btns = [b for b in at.button if b.label == "Run Strength Sweep"]
    assert len(run_sweep_btns) == 1
    run_sweep_btns[0].click().run()
    assert not at.exception
    assert "sweep_df" in at.session_state

    stop_btns = [b for b in at.button if b.label == "Stop Sweep"]
    if stop_btns:
        stop_btns[0].click().run()

    if "active_sweep_job" in at.session_state and isinstance(at.session_state["active_sweep_job"], dict):
        at.session_state["active_sweep_job"]["stop_requested"] = True