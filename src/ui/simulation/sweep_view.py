"""
sweep_view.py

Dedicated Strength Sweep tab with synchronous multi-core wave execution via st.empty(),
progressive per-wave SQLite persistence, and zero fragment/thread race conditions.
"""

from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
import importlib
import os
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
    finalize_sweep_cell, find_all_cached_sweep_points, merge_snapshots,
)
from src.ui.simulation.sweep_export import SWEEP_CSV, export_cell_funnel_csv, save_sweep_summary_csv, summary_row

def _init_worker() -> None:
    import logging
    import os
    os.environ["STREAMLIT_LOG_LEVEL"] = "error"
    logging.getLogger("streamlit").setLevel(logging.ERROR)
    logging.disable(logging.WARNING)

@st.cache_resource
def _get_warm_worker_pool(_app_version: str) -> ProcessPoolExecutor:
    return ProcessPoolExecutor(
        max_workers=max(1, (os.cpu_count() or 2) - 1),
        initializer=_init_worker,
    )

def _build_wave_tasks(cfg: SimulationConfig, grid_pairs: list[tuple[float, float]], batch: int, prefs: dict) -> list[tuple]:
    n_grid = max(1, len(grid_pairs))
    n_workers = max(1, (os.cpu_count() or 2) - 1)
    sub_splits = max(1, min(batch // 10, n_workers // n_grid))
    tasks = []
    for r, c in grid_pairs:
        base_b, rem_b = divmod(batch, sub_splits)
        for s_idx in range(sub_splits):
            cnt = base_b + (1 if s_idx < rem_b else 0)
            if cnt > 0:
                tasks.append((cfg, r, c, cnt, prefs))
    return tasks

def _execute_wave_tasks(tasks: list[tuple], app_version: str, on_task_done=None) -> dict[tuple[float, float], dict]:
    task_fn = importlib.import_module("src.ui.simulation.sweep_engine").run_wave_batch_task
    for attempt in range(2):
        pool = _get_warm_worker_pool(app_version)
        wave_raw: dict[tuple[float, float], dict] = {}
        try:
            futures = {pool.submit(task_fn, t): t for t in tasks}
            for fut in as_completed(futures):
                rc, raw_pt = fut.result()
                wave_raw[rc] = merge_snapshots(wave_raw.get(rc), raw_pt)
                if on_task_done is not None:
                    on_task_done(len(wave_raw))
            return wave_raw
        except BrokenProcessPool:
            _get_warm_worker_pool.clear()
            if attempt == 1:
                raise
    return {}

def render_strength_sweep_tab(current_cfg: SimulationConfig, pool_matching_runs: bool = True) -> None:
    st.subheader("Strength Sensitivity Sweep (2027 Strategy)")
    prefs = load_preferences()
    current_cfg.program_weight_overrides = dict(prefs.get("program_weight_overrides", {}))
    grid_pairs, sweep_trials = render_sweep_grid_controls(current_cfg)
    cached_map = find_all_cached_sweep_points(current_cfg, prefs) if pool_matching_runs else {}
    prog_meta = {p.program_id: p for p in load_programs(year=2027, match_only=False).values()}
    app_ver = get_version()

    c_opt, c_btn1, c_btn2 = st.columns((1.4, 1.1, 1.7))
    c_opt.selectbox("Color Heatmap By", options=("Match Odds (%)", "Avg Interviews", "Avg Matched Rank", "Unmatched Risk (%)"), key="sweep_heatmap_color_metric")
    c_btn1.write("")
    run_clicked = c_btn1.button("Run Strength Sweep", type="primary", key="run_sweep_btn")
    c_btn2.write("")
    if cached_map and c_btn2.button(f"Load All Stored Pooled ({len(cached_map)} pts)", key="load_sweep_btn"):
        st.session_state.pop("sim_stopped", None)
        st.session_state["sweep_df"] = pd.DataFrame([summary_row(r, c, d) for (r, c), d in cached_map.items()])
        st.session_state["sweep_cell_results"] = dict(cached_map)

    if st.session_state.pop("sim_stopped", False):
        st.session_state.pop("active_sweep_job", None)
        st.warning("Simulation stopped early. Showing partial results from completed waves.")

    prog_box = st.empty()
    res_box = st.empty()

    if run_clicked:
        st.session_state.pop("sim_stopped", None)
        wave_sz = max(10, sweep_trials // 5)
        st.session_state["active_sweep_job"] = {
            "grid_pairs": list(grid_pairs),
            "target_trials": sweep_trials,
            "wave_sz": wave_sz,
            "completed_trials": 0,
            "wave_step": 0,
            "wave_accum": {},
        }

    job = st.session_state.get("active_sweep_job")
    if job is not None:
        j_pairs = job["grid_pairs"]
        j_target = job["target_trials"]
        j_wave_sz = job["wave_sz"]
        j_done = job["completed_trials"]
        n_grid = max(1, len(j_pairs))
        rem_trials = max(0, j_target - j_done)
        n_rem_waves = (rem_trials + j_wave_sz - 1) // j_wave_sz
        total_tasks = max(1, sum(
            len(_build_wave_tasks(current_cfg, j_pairs, min(j_wave_sz, rem_trials - w * j_wave_sz), prefs))
            for w in range(n_rem_waves)
        ))

        if j_done == 0:
            init_cells = {rc: cached_map.get(rc) for rc in j_pairs}
            init_df = pd.DataFrame([summary_row(r, c, init_cells[(r, c)]) for r, c in j_pairs])
            init_res = {k: v for k, v in init_cells.items() if v is not None}
            st.session_state["sweep_df"], st.session_state["sweep_cell_results"] = init_df, init_res
            if init_res:
                with res_box.container():
                    render_sweep_results_and_drilldown(init_df, init_res, prefs, is_live=True, live_step=0)

        t0 = time.perf_counter()
        tasks_done = 0
        bar = prog_box.progress(0.0, text=f"Resuming sweep — {j_done} / {j_target} trials/box (0.0s)")

        for w in range(n_rem_waves):
            batch = min(j_wave_sz, rem_trials - w * j_wave_sz)
            tasks = _build_wave_tasks(current_cfg, j_pairs, batch, prefs)

            def _on_tick(boxes_done: int, _done: int = j_done) -> None:
                nonlocal tasks_done
                tasks_done += 1
                bar.progress(
                    min(1.0, tasks_done / total_tasks),
                    text=f"Running (box {boxes_done}/{n_grid}) — {_done} / {j_target} trials/box ({time.perf_counter() - t0:.1f}s)",
                )

            wave_raw = _execute_wave_tasks(tasks, app_ver, on_task_done=_on_tick)
            j_done += batch
            job["completed_trials"] = j_done
            job["wave_step"] += 1
            is_done = j_done >= j_target

            cells = dict(st.session_state.get("sweep_cell_results", {}))
            for r_val, c_val in j_pairs:
                rc = (r_val, c_val)
                if rc not in wave_raw:
                    continue
                job["wave_accum"][rc] = merge_snapshots(job["wave_accum"].get(rc), wave_raw[rc])
                pt = finalize_sweep_cell(
                    current_cfg, r_val, c_val, wave_raw[rc], prefs, pool_matching_runs, job["wave_accum"][rc]
                )
                if is_done:
                    export_cell_funnel_csv(r_val, c_val, pt, prefs, prog_meta)
                cells[rc] = pt

            df = pd.DataFrame([summary_row(r, c, cells.get((r, c))) for r, c in j_pairs])
            st.session_state["sweep_df"], st.session_state["sweep_cell_results"] = df, cells
            bar.progress(
                min(1.0, tasks_done / total_tasks),
                text=f"Completed {j_done} / {j_target} trials/box ({time.perf_counter() - t0:.1f}s)",
            )
            with res_box.container():
                render_sweep_results_and_drilldown(df, cells, prefs, is_live=(not is_done), live_step=job["wave_step"])
            if is_done:
                save_sweep_summary_csv(df)
                st.session_state.pop("active_sweep_job", None)

        prog_box.empty()
        return

    if "sweep_df" not in st.session_state:
        if cached_map:
            st.session_state["sweep_df"] = pd.DataFrame([summary_row(r, c, d) for (r, c), d in cached_map.items()])
        elif SWEEP_CSV.exists():
            st.session_state["sweep_df"] = pd.read_csv(SWEEP_CSV)
    if "sweep_cell_results" not in st.session_state and cached_map:
        st.session_state["sweep_cell_results"] = dict(cached_map)

    if "sweep_df" in st.session_state:
        with res_box.container():
            render_sweep_results_and_drilldown(st.session_state["sweep_df"], st.session_state.get("sweep_cell_results", {}), prefs)