"""
test_bayesian_and_whatif.py

Regression tests for:
1. Paired Common Random Numbers proposal-index reset (run_paired_simulation)
2. Multi-core What-If batch execution and PyArrow delta table compatibility
3. Bayesian posterior-weighted sweep snapshot schema and research weight inference
"""

import random
import numpy as np
import pandas as pd
import pyarrow as pa

from src.analysis.bayesian_strength import (
    build_posterior_weighted_snapshot,
    compute_posterior_weighted_sweep,
    infer_program_research_weights,
    run_bayesian_strength_grid,
)
from src.data.program_loader import load_programs
from src.models.config import SimulationConfig
from src.simulation.simulation import run_paired_simulation
from src.ui.programs.rol_whatif_engine import (
    build_comparison_snapshot,
    build_program_delta_df,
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

    for seed in range(15):
        random.seed(seed)
        np.random.seed(seed)
        ra, rb = run_paired_simulation(cfg, base_prefs, identical_wi)
        assert ra["matched"] == rb["matched"]
        assert ra["matched_program"] == rb["matched_program"]
        assert ra["matched_rank"] == rb["matched_rank"]

    top_pid = pids[0]
    base_top, wi_top = 0, 0
    for seed in range(40):
        random.seed(100 + seed)
        np.random.seed(100 + seed)
        ra, rb = run_paired_simulation(cfg, base_prefs, extended_wi)
        base_top += int(ra["matched_program"] == top_pid)
        wi_top += int(rb["matched_program"] == top_pid)

    assert base_top > 0
    assert wi_top > 0


def test_paired_batch_task_and_pyarrow_delta_table():
    progs = load_programs(year=2027, match_only=True)
    pids = [p.program_id for p in list(progs.values())[:6]]
    base_prefs = _sample_prefs(pids)
    cfg = SimulationConfig(year=2027, condition_on_outcomes=False)

    acc_a, acc_b = run_paired_batch_task((cfg, base_prefs, base_prefs, 20))
    snap = build_comparison_snapshot(acc_a, base_prefs, acc_b, base_prefs)
    assert snap["base_m"]["trials"] == 20
    assert (snap["delta_df"]["Paired Delta %"] == 0.0).all()

    p_a = _sample_prefs(pids[:3])
    p_b = _sample_prefs([pids[0], pids[1], pids[3]])
    df = build_program_delta_df(
        {"trials": 100, "matched_programs": {pids[0]: 40, pids[2]: 10}},
        p_a,
        {"trials": 100, "matched_programs": {pids[0]: 40, pids[3]: 15}},
        p_b,
    )
    table = pa.Table.from_pandas(df)
    assert table.num_rows == 4
    assert "-" in df["Baseline Rank"].tolist()


def test_posterior_weighted_snapshot_and_weight_inference():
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
            "trials": 100, "year": 2027, "matches": 80, "match_probability": 0.80,
            "average_interviews": 8.0, "average_matched_rank": 2.0,
            "matched_programs": {pid0: 50, pid1: 30},
            "interviewed_programs": {pid0: 85, pid1: 70},
            "matched_ranks_list": [1] * 50 + [2] * 30,
        },
        (0.40, 0.30): {
            "trials": 100, "year": 2027, "matches": 20, "match_probability": 0.20,
            "average_interviews": 2.0, "average_matched_rank": 4.0,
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
    assert w_stats is not None and 20.0 <= w_stats["weighted_match_odds"] <= 80.0

    snap = build_posterior_weighted_snapshot(cell_results, post_res)
    assert snap is not None and snap["matched_programs"][pid0] > 0

    biased_post = run_bayesian_strength_grid(
        outcomes_df, name_to_prog, cfg,
        use_flat_prior=False, r_prior_mean=0.90, r_prior_std=0.05, c_prior_mean=0.15, c_prior_std=0.05,
    )
    inv_w = infer_program_research_weights(outcomes_df, name_to_prog, cfg, biased_post).iloc[0]
    rej_w = infer_program_research_weights(outcomes_df.assign(Outcome="Rejected"), name_to_prog, cfg, biased_post).iloc[0]
    assert inv_w["Inferred Wt"] > inv_w["Default Wt"]
    assert rej_w["Inferred Wt"] < rej_w["Default Wt"]