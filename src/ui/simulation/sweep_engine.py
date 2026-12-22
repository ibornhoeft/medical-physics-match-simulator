"""
sweep_engine.py

Grid configuration, parallel in-memory wave batching, and SQLite pooling.
"""

from collections import Counter
from copy import deepcopy

from src.data.database import (
    compute_config_hash, get_connection, initialize_database, load_pooled_results, save_simulation_run,
)
from src.models.config import SimulationConfig
from src.simulation.simulation import run_single_simulation


def point_config(base_config: SimulationConfig, r_val: float, c_val: float, trials: int) -> SimulationConfig:
    cfg = deepcopy(base_config)
    cfg.year, cfg.trials = 2027, trials
    cfg.research_strength, cfg.clinical_strength = r_val, c_val
    cfg.applicant_strength = round(0.5 * (r_val + c_val), 3)
    return cfg


def find_all_cached_sweep_points(base_config: SimulationConfig, prefs: dict) -> dict[tuple[float, float], dict]:
    initialize_database()
    conn = get_connection()
    try:
        distinct_rc = conn.execute(
            "SELECT DISTINCT research_strength, clinical_strength FROM simulation_runs WHERE personalized = 1 AND year = 2027"
        ).fetchall()
    finally:
        conn.close()
    cached: dict[tuple[float, float], dict] = {}
    for r_raw, c_raw in distinct_rc:
        r_val, c_val = round(float(r_raw), 2), round(float(c_raw), 2)
        pt_hash, _ = compute_config_hash(point_config(base_config, r_val, c_val, 100), prefs, personalized=True)
        pooled = load_pooled_results(pt_hash)
        if pooled is not None:
            cached[(r_val, c_val)] = pooled
    return dict(sorted(cached.items()))


def merge_snapshots(prev: dict | None, batch: dict) -> dict:
    if prev is None:
        return batch
    tot_t, tot_m = prev["trials"] + batch["trials"], prev["matches"] + batch["matches"]
    tot_int = prev["average_interviews"] * prev["trials"] + batch["average_interviews"] * batch["trials"]
    ranks = list(prev.get("matched_ranks_list", [])) + list(batch.get("matched_ranks_list", []))
    return {
        **batch, "trials": tot_t, "matches": tot_m, "match_probability": tot_m / max(1, tot_t),
        "average_interviews": tot_int / max(1, tot_t),
        "average_matched_rank": (sum(ranks) / len(ranks)) if ranks else None,
        "matched_programs": dict(Counter(prev["matched_programs"]) + Counter(batch["matched_programs"])),
        "interviewed_programs": dict(Counter(prev["interviewed_programs"]) + Counter(batch["interviewed_programs"])),
        "matched_ranks_list": ranks,
    }


def run_wave_batch(base_config: SimulationConfig, r_val: float, c_val: float, batch_trials: int, prefs: dict) -> dict:
    cfg = point_config(base_config, r_val, c_val, batch_trials)
    matches, interviews, ranks, m_progs, i_progs = 0, 0, [], Counter(), Counter()
    for _ in range(batch_trials):
        res = run_single_simulation(cfg, preferences=prefs, personalized=True, run_validation=False)
        interviews += res["interviews"]
        i_progs.update(res.get("interviewed_programs", []))
        if res["matched"]:
            matches += 1
            if res["matched_program"] is not None:
                m_progs[res["matched_program"]] += 1
            if res["matched_rank"] is not None:
                ranks.append(res["matched_rank"])
    return {
        "trials": batch_trials, "year": 2027, "strength": cfg.applicant_strength,
        "matches": matches, "match_probability": matches / batch_trials, "average_interviews": interviews / batch_trials,
        "average_matched_rank": (sum(ranks) / len(ranks)) if ranks else None,
        "matched_programs": dict(m_progs), "interviewed_programs": dict(i_progs),
        "matched_ranks_list": ranks, "runtime": 0.0, "calibration_mode": False,
    }


def run_wave_batch_task(args: tuple[SimulationConfig, float, float, int, dict]) -> tuple[tuple[float, float], dict]:
    base_config, r_val, c_val, batch_trials, prefs = args
    return (r_val, c_val), run_wave_batch(base_config, r_val, c_val, batch_trials, prefs)


def finalize_sweep_cell(
    base_config: SimulationConfig, r_val: float, c_val: float,
    wave_run: dict, prefs: dict, pool_matching_runs: bool, cumulative_run: dict | None = None,
) -> dict:
    cfg = point_config(base_config, r_val, c_val, wave_run["trials"])
    pt_hash = save_simulation_run(cfg, prefs, wave_run)
    fallback = cumulative_run if cumulative_run is not None else wave_run
    fallback["config_hash"] = pt_hash
    return (load_pooled_results(pt_hash) if pool_matching_runs else fallback) or fallback