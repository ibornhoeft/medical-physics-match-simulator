"""
rol_whatif_engine.py

Paired Common Random Numbers comparison engine for Baseline ROL vs. What-If ROL.
"""

from collections import Counter
from copy import deepcopy
import pandas as pd

from src.data.program_repository import get_program_name
from src.models.config import SimulationConfig
from src.simulation.simulation import run_paired_simulation


def make_empty_acc() -> dict:
    return {"trials": 0, "matches": 0, "interviews": 0, "ranks": [], "m_progs": Counter(), "i_progs": Counter()}


def update_acc(acc: dict, res: dict) -> None:
    acc["trials"] += 1
    acc["interviews"] += res["interviews"]
    acc["i_progs"].update(res.get("interviewed_programs", []))
    if res["matched"]:
        acc["matches"] += 1
        if res["matched_program"] is not None:
            acc["m_progs"][res["matched_program"]] += 1
        if res["matched_rank"] is not None:
            acc["ranks"].append(res["matched_rank"])


def finalize_acc(acc: dict) -> dict:
    n = max(1, acc["trials"])
    ranks = acc["ranks"]
    return {
        "trials": acc["trials"], "matches": acc["matches"],
        "match_probability": acc["matches"] / n, "average_interviews": acc["interviews"] / n,
        "average_matched_rank": (sum(ranks) / len(ranks)) if ranks else None,
        "matched_programs": dict(acc["m_progs"]), "interviewed_programs": dict(acc["i_progs"]),
        "matched_ranks_list": list(ranks),
    }


def summarize_rol_metrics(snap: dict, prefs: dict) -> dict:
    n = max(1, snap["trials"])
    m_cnt = max(1, snap["matches"])
    t1, t2 = int(prefs.get("tier1_cutoff", 15)), int(prefs.get("tier2_cutoff", 20))
    ranks = snap["matched_ranks_list"]
    t1_c = sum(1 for r in ranks if r <= t1)
    t2_c = sum(1 for r in ranks if t1 < r <= t2)
    m_p = 100.0 * snap["match_probability"]
    return {
        "trials": n, "match_pct": m_p,
        "t1_pct": 100.0 * t1_c / n, "t2_pct": 100.0 * t2_c / n,
        "safety_pct": max(0.0, m_p - 100.0 * (t1_c + t2_c) / n),
        "cond_t1_pct": (100.0 * t1_c / m_cnt) if snap["matches"] > 0 else 0.0,
        "unmatched_pct": 100.0 - m_p, "avg_rank": snap["average_matched_rank"],
    }


def build_program_delta_df(base_snap: dict, base_prefs: dict, wi_snap: dict, wi_prefs: dict) -> pd.DataFrame:
    base_rank = {int(pid): i + 1 for i, pid in enumerate(base_prefs.get("ranking", []))}
    wi_rank = {int(pid): i + 1 for i, pid in enumerate(wi_prefs.get("ranking", []))}
    all_pids = list(dict.fromkeys(list(wi_rank.keys()) + list(base_rank.keys())))
    bn, wn = max(1, base_snap["trials"]), max(1, wi_snap["trials"])
    bm = {int(k): v for k, v in base_snap.get("matched_programs", {}).items()}
    wm = {int(k): v for k, v in wi_snap.get("matched_programs", {}).items()}

    rows = []
    for pid in all_pids:
        b_pct = round(100.0 * bm.get(pid, 0) / bn, 1)
        w_pct = round(100.0 * wm.get(pid, 0) / wn, 1)
        rows.append({
            "Program": get_program_name(pid),
            "Baseline Rank": f"#{base_rank[pid]}" if pid in base_rank else "-",
            "What-If Rank": f"#{wi_rank[pid]}" if pid in wi_rank else "-",
            "Baseline Match %": b_pct,
            "What-If Match %": w_pct,
            "Paired Delta %": round(w_pct - b_pct, 1),
        })
    return pd.DataFrame(rows)



def build_comparison_snapshot(acc_a: dict, base_prefs: dict, acc_b: dict, wi_prefs: dict) -> dict:
    b_snap, w_snap = finalize_acc(acc_a), finalize_acc(acc_b)
    return {
        "base_m": summarize_rol_metrics(b_snap, base_prefs),
        "wi_m": summarize_rol_metrics(w_snap, wi_prefs),
        "delta_df": build_program_delta_df(b_snap, base_prefs, w_snap, wi_prefs),
    }


def prepare_paired_config(base_cfg: SimulationConfig, prefs: dict) -> SimulationConfig:
    cfg = deepcopy(base_cfg)
    cfg.year = 2027
    cfg.program_weight_overrides = dict(prefs.get("program_weight_overrides", {}))
    return cfg


def run_paired_batch_task(args: tuple[SimulationConfig, dict, dict, int]) -> tuple[dict, dict]:
    cfg, base_prefs, wi_prefs, count = args
    acc_a, acc_b = make_empty_acc(), make_empty_acc()
    for _ in range(count):
        ra, rb = run_paired_simulation(cfg, base_prefs, wi_prefs)
        update_acc(acc_a, ra)
        update_acc(acc_b, rb)
    return acc_a, acc_b


def merge_acc(target: dict, chunk: dict) -> None:
    target["trials"] += chunk["trials"]
    target["matches"] += chunk["matches"]
    target["interviews"] += chunk["interviews"]
    target["ranks"].extend(chunk["ranks"])
    target["m_progs"].update(chunk["m_progs"])
    target["i_progs"].update(chunk["i_progs"])