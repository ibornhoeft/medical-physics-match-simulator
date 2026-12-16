"""
sweep_view.py

Dedicated Strength Sweep tab with background-threaded wave execution so the UI
and heatmap cell click drill-downs remain 100% responsive during active sweeps.
"""

from concurrent.futures import ProcessPoolExecutor
import os
import threading
import time
import pandas as pd
import streamlit as st

from src.data.program_loader import load_programs
from src.models.config import SimulationConfig
from src.simulation.version import get_version
from src.ui.programs.preferences_editor import load_preferences
from src.ui.simulation.sweep_controls import render_sweep_grid_controls
from src.ui.simulation.sweep_drilldown import render_sweep_results_and_drilldown
from src.ui.simulation.sweep_engine import (
    finalize_sweep_cell, find_all_cached_sweep_points, merge_snapshots, run_wave_batch_task,
)
from src.ui.simulation.sweep_export import SWEEP_CSV, export_cell_funnel_csv, save_sweep_summary_csv, summary_row

@st.cache_resource
def _get_warm_worker_pool(_app_version: str) -> ProcessPoolExecutor:
    return ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1))

def _background_sweep_worker(job: dict, prefs: dict, pool_runs: bool, prog_meta: dict) -> None:
    pool = _get_warm_worker_pool(get_version())
    for w in range(job["n_waves"]):
        if job.get("stop_requested"):
            break
        batch = min(job["wave_size"], job["total_trials"] - w * job["wave_size"])
        tasks = [(job["cfg"], r, c, batch, prefs) for r, c in job["grid_pairs"]]
        
        try:
            for rc, raw_pt in pool.map(run_wave_batch_task, tasks):
                if job.get("stop_requested"):
                    break
                job["new_runs"][rc] = merge_snapshots(job["new_runs"].get(rc), raw_pt)
        except RuntimeError:
            break

        if job.get("stop_requested"):
            break
        job["wave"] = w + 1
        is_done = job["wave"] >= job["n_waves"]
        cells = {}
        for r_val, c_val in job["grid_pairs"]:
            rc = (r_val, c_val)
            if is_done:
                pt = finalize_sweep_cell(job["cfg"], r_val, c_val, job["new_runs"][rc], prefs, pool_runs)
                export_cell_funnel_csv(r_val, c_val, pt, prefs, prog_meta)
            else:
                pt = merge_snapshots(job["cached_map"].get(rc), job["new_runs"][rc]) if pool_runs else job["new_runs"][rc]
            cells[rc] = pt

        df = pd.DataFrame([summary_row(r, c, cells[(r, c)]) for r, c in job["grid_pairs"]])
        job["latest_df"], job["latest_cells"] = df, cells
        if is_done:
            save_sweep_summary_csv(df)
    job["done"] = True

def render_strength_sweep_tab(current_cfg: SimulationConfig, pool_matching_runs: bool = True) -> None:
    st.subheader("Strength Sensitivity Sweep (2027 Strategy)")
    prefs = load_preferences()
    current_cfg.program_weight_overrides = dict(prefs.get("program_weight_overrides", {}))
    grid_pairs, sweep_trials = render_sweep_grid_controls(current_cfg)
    cached_map = find_all_cached_sweep_points(current_cfg, prefs) if pool_matching_runs else {}
    prog_meta = {p.program_id: p for p in load_programs(year=2027, match_only=False).values()}

    c_opt, c_btn1, c_btn2 = st.columns((1.4, 1.1, 1.7))
    c_opt.selectbox("Color Heatmap By", options=("Match Odds (%)", "Avg Interviews", "Avg Matched Rank", "Unmatched Risk (%)"), key="sweep_heatmap_color_metric")
    c_btn1.write("")
    active_job = st.session_state.get("active_sweep_job")
    if active_job and not active_job.get("done"):
        if c_btn1.button("Stop Sweep", type="secondary", key="stop_sweep_btn"):
            active_job["stop_requested"] = True
            st.session_state.pop("active_sweep_job", None)
            st.rerun()
    elif c_btn1.button("Run Strength Sweep", type="primary", key="run_sweep_btn"):
        wave_sz = max(10, sweep_trials // 5)
        n_waves = (sweep_trials + wave_sz - 1) // wave_sz
        init_cells = {rc: cached_map.get(rc) for rc in grid_pairs}
        init_df = pd.DataFrame([summary_row(r, c, init_cells[(r, c)]) for r, c in grid_pairs])
        init_res = {k: v for k, v in init_cells.items() if v is not None}
        st.session_state["sweep_df"], st.session_state["sweep_cell_results"] = init_df, init_res
        job = {
            "cfg": current_cfg, "grid_pairs": grid_pairs, "total_trials": sweep_trials, "wave_size": wave_sz,
            "n_waves": n_waves, "wave": 0, "new_runs": {}, "cached_map": cached_map, "t0": time.perf_counter(),
            "latest_df": init_df, "latest_cells": init_res, "done": False, "stop_requested": False,
        }
        st.session_state["active_sweep_job"] = job
        threading.Thread(target=_background_sweep_worker, args=(job, prefs, pool_matching_runs, prog_meta), daemon=True).start()
        st.rerun()

    c_btn2.write("")
    if not active_job and cached_map and c_btn2.button(f"Load All Stored Pooled ({len(cached_map)} pts)", key="load_sweep_btn"):
        st.session_state["sweep_df"] = pd.DataFrame([summary_row(r, c, d) for (r, c), d in cached_map.items()])
        st.session_state["sweep_cell_results"] = dict(cached_map)

    if "sweep_df" not in st.session_state:
        if cached_map:
            st.session_state["sweep_df"] = pd.DataFrame([summary_row(r, c, d) for (r, c), d in cached_map.items()])
        elif SWEEP_CSV.exists():
            st.session_state["sweep_df"] = pd.read_csv(SWEEP_CSV)
    if "sweep_cell_results" not in st.session_state and cached_map:
        st.session_state["sweep_cell_results"] = dict(cached_map)

    if active_job:
        @st.fragment(run_every=1.0)
        def _live_sweep_monitor() -> None:
            job = st.session_state.get("active_sweep_job")
            if not job:
                return
            st.session_state["sweep_df"] = job["latest_df"]
            st.session_state["sweep_cell_results"] = job["latest_cells"]
            w, nw = job["wave"], job["n_waves"]
            done_t = min(job["total_trials"], w * job["wave_size"])
            st.progress(w / max(1, nw), text=f"Wave {w} / {nw} — {done_t} / {job['total_trials']} trials/box ({time.perf_counter() - job['t0']:.1f}s)")
            render_sweep_results_and_drilldown(st.session_state["sweep_df"], st.session_state["sweep_cell_results"], prefs)
            if job.get("done"):
                st.session_state.pop("active_sweep_job", None)
                st.rerun()

        _live_sweep_monitor()
    elif "sweep_df" in st.session_state:
        render_sweep_results_and_drilldown(st.session_state["sweep_df"], st.session_state.get("sweep_cell_results", {}), prefs)