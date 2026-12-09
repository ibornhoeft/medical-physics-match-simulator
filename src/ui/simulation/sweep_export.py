"""
sweep_export.py

Per-cell funnel CSV exports and summary table formatting for strength sweeps.
"""

from pathlib import Path
import numpy as np
import pandas as pd
from src.data.program_repository import get_program_name

SWEEP_CSV = Path("data/outputs/ranking_simulations/streamlit_strength_sweep.csv")


def save_sweep_summary_csv(df: pd.DataFrame) -> None:
    SWEEP_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SWEEP_CSV, index=False)


def export_cell_funnel_csv(r_val: float, c_val: float, disp: dict, prefs: dict, prog_meta: dict) -> None:
    funnel_dir = Path("data/outputs/ranking_simulations/sweep_funnels")
    funnel_dir.mkdir(parents=True, exist_ok=True)
    n_trials = max(1, int(disp["trials"]))
    matched_map = {int(k): v for k, v in disp.get("matched_programs", {}).items()}
    int_map = {int(k): v for k, v in disp.get("interviewed_programs", {}).items()}
    rows, cum_prob = [], 0.0
    for idx, pid in enumerate([int(x) for x in prefs.get("ranking", [])], start=1):
        m_prob = matched_map.get(pid, 0) / n_trials
        cum_prob += m_prob
        meta = prog_meta.get(pid)
        rows.append({
            "Rank": idx, "Program": get_program_name(pid), "Track": meta.track if meta else "-",
            "Positions": meta.positions if meta else 0,
            "PhD Only": "Yes" if (meta and getattr(meta, "phd_required", False)) else "No",
            "Interview %": round(100 * int_map.get(pid, 0) / n_trials, 1),
            "Match %": round(100 * m_prob, 1), "Cumulative Match %": round(100 * cum_prob, 1),
        })
    pd.DataFrame(rows).to_csv(funnel_dir / f"funnel_R{r_val:.2f}_C{c_val:.2f}.csv", index=False)


def summary_row(r_val: float, c_val: float, disp: dict | None) -> dict:
    if disp is None:
        return {
            "Profile": f"R={r_val:.2f} / C={c_val:.2f}", "Research": r_val, "Clinical": c_val,
            "Total Trials": 0, "Match Odds (%)": np.nan, "Unmatched Risk (%)": np.nan,
            "Avg Interviews": np.nan, "Avg Matched Rank": np.nan,
        }
    avg_rk = disp.get("average_matched_rank")
    return {
        "Profile": f"R={r_val:.2f} / C={c_val:.2f}", "Research": r_val, "Clinical": c_val,
        "Total Trials": int(disp["trials"]), "Match Odds (%)": round(100 * disp["match_probability"], 1),
        "Unmatched Risk (%)": round(100 * (1.0 - disp["match_probability"]), 1),
        "Avg Interviews": round(disp["average_interviews"], 2),
        "Avg Matched Rank": round(avg_rk, 1) if avg_rk is not None else np.nan,
    }