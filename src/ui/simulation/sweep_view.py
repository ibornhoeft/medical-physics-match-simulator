"""
strength_sweep_view.py

Controls and execution loop for 1D and 2D applicant strength sensitivity sweeps.
"""

from collections import Counter
from copy import deepcopy
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st

from src.data.database import compute_config_hash, load_pooled_results, save_simulation_run
from src.models.config import SimulationConfig
from src.simulation.power import keep_awake
from src.simulation.simulation import run_single_simulation
from src.ui.simulation.strength_heatmap import render_strength_heatmap


def _build_sweep_grid(base_config: SimulationConfig) -> tuple[list[tuple[float, float]], int]:
    if not base_config.use_two_factor_strength:
        c1, c2, c3 = st.columns(3)
        s_min = c1.number_input("Min Strength", 0.10, 0.90, 0.50, 0.05, key="sw_ov_min")
        s_max = c2.number_input("Max Strength", s_min, 0.95, 0.90, 0.05, key="sw_ov_max")
        trials = int(c3.number_input("New Trials / Point", 50, 2000, 250, 50, key="sw_trials"))
        vals = np.round(np.arange(s_min, s_max + 0.001, 0.05), 2)
        return [(float(v), float(v)) for v in vals], trials

    mode = st.radio(
        "Sweep Mode",
        options=("Sweep Both Independently", "Sweep Research (fix Clinical)", "Sweep Clinical (fix Research)"),
        horizontal=True,
        key="sweep_axis_radio",
    )
    if mode == "Sweep Both Independently":
        c1, c2, c3, c4, c5 = st.columns(5)
        r_min = c1.number_input("Min Research", 0.10, 0.95, 0.60, 0.05, key="sw_b_rmin")
        r_max = c2.number_input("Max Research", r_min, 0.99, 0.85, 0.05, key="sw_b_rmax")
        c_min = c3.number_input("Min Clinical", 0.05, 0.90, 0.15, 0.05, key="sw_b_cmin")
        c_max = c4.number_input("Max Clinical", c_min, 0.95, 0.30, 0.05, key="sw_b_cmax")
        trials = int(c5.number_input("New Trials / Point", 50, 2000, 200, 50, key="sw_trials"))
        r_vals = np.round(np.arange(r_min, r_max + 0.001, 0.05), 2)
        c_vals = np.round(np.arange(c_min, c_max + 0.001, 0.05), 2)
        return [(float(r), float(c)) for r in r_vals for c in c_vals], trials

    if mode == "Sweep Research (fix Clinical)":
        c1, c2, c3, c4 = st.columns(4)
        r_min = c1.number_input("Min Research", 0.10, 0.95, 0.50, 0.05, key="sw_r_min")
        r_max = c2.number_input("Max Research", r_min, 0.99, 0.90, 0.05, key="sw_r_max")
        c_fix = float(c3.number_input("Fixed Clinical", 0.05, 0.95, float(base_config.clinical_strength), 0.05, key="sw_c_fix"))
        trials = int(c4.number_input("New Trials / Point", 50, 2000, 250, 50, key="sw_trials"))
        return [(float(r), round(c_fix, 2)) for r in np.round(np.arange(r_min, r_max + 0.001, 0.05), 2)], trials

    c1, c2, c3, c4 = st.columns(4)
    c_min = c1.number_input("Min Clinical", 0.05, 0.90, 0.10, 0.05, key="sw_c_min")
    c_max = c2.number_input("Max Clinical", c_min, 0.95, 0.40, 0.05, key="sw_c_max")
    r_fix = float(c3.number_input("Fixed Research", 0.10, 0.99, float(base_config.research_strength), 0.05, key="sw_r_fix"))
    trials = int(c4.number_input("New Trials / Point", 50, 2000, 250, 50, key="sw_trials"))
    return [(round(r_fix, 2), float(c)) for c in np.round(np.arange(c_min, c_max + 0.001, 0.05), 2)], trials


def render_strength_sweep(base_config: SimulationConfig, prefs: dict, pool_matching_runs: bool = True) -> None:
    sweep_csv = Path("data/outputs/ranking_simulations/streamlit_strength_sweep.csv")
    st.divider()
    st.subheader("Strength Sensitivity Sweep (2027 Strategy)")
    grid_pairs, sweep_trials = _build_sweep_grid(base_config)
    st.caption(f"Sweep grid contains **{len(grid_pairs)} point(s)** ({len(grid_pairs) * sweep_trials:,} total new trials).")

    if st.button("Run Strength Sweep", key="run_sweep_btn"):
        with keep_awake():
            rows, bar = [], st.progress(0)
            for idx, (r_val, c_val) in enumerate(grid_pairs):
                cfg = deepcopy(base_config)
                cfg.year, cfg.trials = 2027, sweep_trials
                cfg.research_strength, cfg.clinical_strength = r_val, c_val
                cfg.applicant_strength = round(0.5 * (r_val + c_val), 3)

                matches, interviews, ranks = 0, 0, []
                m_progs, i_progs = Counter(), Counter()
                for _ in range(sweep_trials):
                    res = run_single_simulation(cfg, preferences=prefs, personalized=True, run_validation=False)
                    interviews += res["interviews"]
                    i_progs.update(res.get("interviewed_programs", []))
                    if res["matched"]:
                        matches += 1
                        if res["matched_program"]:
                            m_progs[res["matched_program"]] += 1
                        if res["matched_rank"] is not None:
                            ranks.append(res["matched_rank"])

                pt_hash, _ = compute_config_hash(cfg, prefs, personalized=True)
                pt = {"config_hash": pt_hash, "trials": sweep_trials, "year": 2027, "strength": cfg.applicant_strength,
                      "matches": matches, "match_probability": matches / sweep_trials, "average_interviews": interviews / sweep_trials,
                      "matched_programs": dict(m_progs), "interviewed_programs": dict(i_progs), "matched_ranks_list": ranks,
                      "runtime": 0.0, "calibration_mode": False}
                save_simulation_run(cfg, prefs, pt)
                disp = (load_pooled_results(pt_hash) if pool_matching_runs else pt) or pt
                avg_rk = disp.get("average_matched_rank") or (sum(ranks) / len(ranks) if ranks else None)
                rows.append({"Profile": f"R={r_val:.2f} / C={c_val:.2f}", "Research": r_val, "Clinical": c_val,
                             "Total Trials": int(disp["trials"]), "Match Odds (%)": round(100 * disp["match_probability"], 1),
                             "Unmatched Risk (%)": round(100 * (1.0 - disp["match_probability"]), 1),
                             "Avg Interviews": round(disp["average_interviews"], 2),
                             "Avg Matched Rank": round(avg_rk, 1) if avg_rk else None})
                bar.progress((idx + 1) / len(grid_pairs))

            st.session_state["sweep_df"] = pd.DataFrame(rows)
            sweep_csv.parent.mkdir(parents=True, exist_ok=True)
            st.session_state["sweep_df"].to_csv(sweep_csv, index=False)

    if "sweep_df" not in st.session_state and sweep_csv.exists():
        st.session_state["sweep_df"] = pd.read_csv(sweep_csv)
    if "sweep_df" in st.session_state:
        df = st.session_state["sweep_df"]
        if df["Research"].nunique() > 1 and df["Clinical"].nunique() > 1:
            render_strength_heatmap(df)
        else:
            st.line_chart(df.set_index("Profile")["Match Odds (%)"])
            st.dataframe(df, width="stretch", hide_index=True)