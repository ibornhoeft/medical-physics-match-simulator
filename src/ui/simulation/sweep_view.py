"""
sweep_view.py

Dedicated Strength Sweep tab with parallel wave convergence and top progress bar.
"""

from concurrent.futures import ProcessPoolExecutor
import os
import time
import pandas as pd
import streamlit as st

from src.data.program_loader import load_programs
from src.models.config import SimulationConfig
from src.simulation.power import keep_awake
from src.ui.programs.preferences_editor import load_preferences
from src.ui.simulation.strength_heatmap import render_strength_heatmap
from src.ui.simulation.sweep_controls import render_sweep_grid_controls
from src.ui.simulation.sweep_drilldown import render_sweep_results_and_drilldown
from src.ui.simulation.sweep_engine import (
    finalize_sweep_cell, find_all_cached_sweep_points, merge_snapshots, run_wave_batch_task,
)
from src.ui.simulation.sweep_export import SWEEP_CSV, export_cell_funnel_csv, save_sweep_summary_csv, summary_row


def _render_live_grid(grid_pairs: list[tuple[float, float]], cells: dict, display_box, live_step: int) -> None:
    df = pd.DataFrame([summary_row(r, c, cells.get((r, c))) for r, c in grid_pairs])
    with display_box.container():
        if df["Research"].nunique() > 1 and df["Clinical"].nunique() > 1:
            render_strength_heatmap(df, is_live=True, live_step=live_step)


def _execute_wave_sweep(
    base_config: SimulationConfig, grid_pairs: list[tuple[float, float]], total_trials: int,
    prefs: dict, pool_matching_runs: bool, prog_meta: dict, cached_map: dict, status_box, display_box,
) -> tuple[pd.DataFrame, dict]:
    wave_size = max(10, total_trials // 5)
    n_waves = (total_trials + wave_size - 1) // wave_size
    new_runs: dict[tuple[float, float], dict] = {}
    t0 = time.perf_counter()
    bar = status_box.progress(0, text=f"Wave 0 / {n_waves} (0 / {total_trials} trials/box)...")

    if pool_matching_runs and cached_map:
        _render_live_grid(grid_pairs, cached_map, display_box, live_step=0)

    workers = min(len(grid_pairs), max(1, (os.cpu_count() or 2) - 1))
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for w in range(n_waves):
            batch = min(wave_size, total_trials - w * wave_size)
            tasks = [(base_config, r, c, batch, prefs) for r, c in grid_pairs]
            for rc, raw_pt in pool.map(run_wave_batch_task, tasks):
                new_runs[rc] = merge_snapshots(new_runs.get(rc), raw_pt)

            done_trials = min(total_trials, (w + 1) * wave_size)
            bar.progress((w + 1) / n_waves, text=f"Wave {w + 1} / {n_waves} — {done_trials} / {total_trials} trials/box ({time.perf_counter() - t0:.1f}s)")
            if w + 1 < n_waves:
                live_cells = {rc: (merge_snapshots(cached_map.get(rc), new_runs[rc]) if pool_matching_runs else new_runs[rc]) for rc in grid_pairs}
                _render_live_grid(grid_pairs, live_cells, display_box, live_step=w + 1)

    cell_results = dict(cached_map) if pool_matching_runs else {}
    for r_val, c_val in grid_pairs:
        final_pt = finalize_sweep_cell(base_config, r_val, c_val, new_runs[(r_val, c_val)], prefs, pool_matching_runs)
        cell_results[(r_val, c_val)] = final_pt
        export_cell_funnel_csv(r_val, c_val, final_pt, prefs, prog_meta)

    status_box.empty()
    return pd.DataFrame([summary_row(r, c, cell_results[(r, c)]) for r, c in grid_pairs]), cell_results


def render_strength_sweep_tab(current_cfg: SimulationConfig, pool_matching_runs: bool = True) -> None:
    st.subheader("Strength Sensitivity Sweep (2027 Strategy)")
    prefs = load_preferences()
    current_cfg.program_weight_overrides = dict(prefs.get("program_weight_overrides", {}))
    grid_pairs, sweep_trials = render_sweep_grid_controls(current_cfg)
    cached_map = find_all_cached_sweep_points(current_cfg, prefs)

    c_opt, c_btn1, c_btn2 = st.columns((1.4, 1.1, 1.7))
    c_opt.selectbox("Color Heatmap By", options=("Match Odds (%)", "Avg Interviews", "Avg Matched Rank", "Unmatched Risk (%)"), key="sweep_heatmap_color_metric")
    c_btn1.write("")
    run_sweep = c_btn1.button("Run Strength Sweep", type="primary", key="run_sweep_btn")
    c_btn2.write("")
    load_sweep = c_btn2.button(f"Load All Stored Pooled ({len(cached_map)} pts)", key="load_sweep_btn") if cached_map else False

    status_box = st.empty()
    display_box = st.empty()
    prog_meta = {p.program_id: p for p in load_programs(year=2027, match_only=False).values()}

    if load_sweep and cached_map:
        for (r, c), disp in cached_map.items():
            export_cell_funnel_csv(r, c, disp, prefs, prog_meta)
        st.session_state["sweep_df"] = pd.DataFrame([summary_row(r, c, d) for (r, c), d in cached_map.items()])
        st.session_state["sweep_cell_results"] = dict(cached_map)
        st.session_state.pop("selected_sweep_cell", None)

    if run_sweep:
        with keep_awake():
            final_df, cell_results = _execute_wave_sweep(current_cfg, grid_pairs, sweep_trials, prefs, pool_matching_runs, prog_meta, cached_map, status_box, display_box)
            st.session_state["sweep_df"], st.session_state["sweep_cell_results"] = final_df, cell_results
            st.session_state.pop("selected_sweep_cell", None)
            save_sweep_summary_csv(final_df)

    if "sweep_df" not in st.session_state:
        if cached_map:
            st.session_state["sweep_df"] = pd.DataFrame([summary_row(r, c, d) for (r, c), d in cached_map.items()])
        elif SWEEP_CSV.exists():
            st.session_state["sweep_df"] = pd.read_csv(SWEEP_CSV)
    if "sweep_cell_results" not in st.session_state and cached_map:
        st.session_state["sweep_cell_results"] = dict(cached_map)

    if "sweep_df" in st.session_state:
        with display_box.container():
            render_sweep_results_and_drilldown(st.session_state["sweep_df"], st.session_state.get("sweep_cell_results", {}), prefs)