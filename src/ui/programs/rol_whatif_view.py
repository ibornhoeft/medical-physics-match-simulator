"""
rol_whatif_view.py

Top-mounted paired Common Random Numbers comparison bar with multi-core parallel waves,
up to 10,000 paired trials, and persistent What-If ROL state.
"""

from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
import importlib
import os
import time
import streamlit as st

from src.models.config import SimulationConfig
from src.simulation.version import get_version
from src.ui.programs.rol_list_widget import render_rol_column
from src.ui.programs.rol_whatif_engine import (
    build_comparison_snapshot, make_empty_acc, merge_acc, prepare_paired_config, run_paired_batch_task,
)

def _init_worker() -> None:
    import logging
    import os
    os.environ["STREAMLIT_LOG_LEVEL"] = "error"
    logging.getLogger("streamlit").setLevel(logging.ERROR)
    logging.disable(logging.WARNING)

@st.cache_resource
def _get_whatif_pool(_app_version: str) -> ProcessPoolExecutor:
    return ProcessPoolExecutor(
        max_workers=max(1, (os.cpu_count() or 2) - 1),
        initializer=_init_worker,
    )

def init_whatif_state(prefs: dict) -> None:
    if "whatif_ranking" not in st.session_state:
        st.session_state["whatif_ranking"] = [int(x) for x in prefs.get("whatif_ranking", prefs.get("ranking", []))]
        st.session_state["whatif_t1"] = int(prefs.get("whatif_t1", prefs.get("tier1_cutoff", 15)))
        st.session_state["whatif_t2"] = int(prefs.get("whatif_t2", prefs.get("tier2_cutoff", 20)))

def _render_comp_metrics(res: dict, is_live: bool = False) -> None:
    bm, wm = res["base_m"], res["wi_m"]
    st.caption(f"Strictly paired Common Random Numbers across **{bm['trials']:,} identical Market cycles**")
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Overall Match", f"{wm['match_pct']:.1f}%", f"{wm['match_pct'] - bm['match_pct']:+.1f}%")
    m2.metric("Tier 1 (All Trials)", f"{wm['t1_pct']:.1f}%", f"{wm['t1_pct'] - bm['t1_pct']:+.1f}%")
    m3.metric("Tier 2 (All Trials)", f"{wm['t2_pct']:.1f}%", f"{wm['t2_pct'] - bm['t2_pct']:+.1f}%")
    m4.metric("Safety (All Trials)", f"{wm['safety_pct']:.1f}%", f"{wm['safety_pct'] - bm['safety_pct']:+.1f}%")
    if wm["avg_rank"] is not None and bm["avg_rank"] is not None:
        m5.metric("Avg Rank (Matched)", f"#{wm['avg_rank']:.1f}", f"{wm['avg_rank'] - bm['avg_rank']:+.1f}", delta_color="inverse")
    with st.expander("Paired Program-by-Program Match Delta Table", expanded=not is_live):
        st.dataframe(res["delta_df"], width="stretch", hide_index=True)

def render_whatif_top_bar(prefs: dict, current_cfg: SimulationConfig | None) -> None:
    init_whatif_state(prefs)
    c1, c2 = st.columns([1.2, 2.8])
    n_trials = int(c1.number_input("Comparison Trials", 50, 10000, 1000, 100, key="wi_trials"))
    c2.write("")
    run_comp = c2.button("Run Paired Side-by-Side Comparison", type="primary", key="wi_run_btn")
    prog_box, res_box = st.empty(), st.empty()

    if run_comp:
        wi_prefs = {
            **deepcopy(prefs),
            "ranking": list(st.session_state["whatif_ranking"]),
            "tier1_cutoff": int(st.session_state["whatif_t1"]),
            "tier2_cutoff": int(st.session_state["whatif_t2"]),
        }
        cfg = prepare_paired_config(current_cfg or SimulationConfig(), prefs)
        acc_a, acc_b = make_empty_acc(), make_empty_acc()
        pool = _get_whatif_pool(get_version())
        n_workers = max(1, (os.cpu_count() or 2) - 1)

        n_waves = 5
        wave_sz = max(1, (n_trials + n_waves - 1) // n_waves)
        t0 = time.perf_counter()
        bar = prog_box.progress(0.0, text=f"Wave 0 / {n_waves} — 0 / {n_trials:,} paired trials...")
        snap = None
        for w in range(n_waves):
            start_t = w * wave_sz
            end_t = min(n_trials, (w + 1) * wave_sz)
            wave_count = end_t - start_t
            if wave_count <= 0:
                break
            base_chunk, rem = divmod(wave_count, n_workers)
            chunks = [base_chunk + (1 if i < rem else 0) for i in range(n_workers) if base_chunk + (1 if i < rem else 0) > 0]
            tasks = [(cfg, prefs, wi_prefs, c) for c in chunks]
            batch_fn = importlib.import_module("src.ui.programs.rol_whatif_engine").run_paired_batch_task
            for ca, cb in pool.map(batch_fn, tasks):

                merge_acc(acc_a, ca)
                merge_acc(acc_b, cb)

            is_last = end_t >= n_trials
            bar.progress(
                end_t / n_trials,
                text=f"Wave {w + 1} / {n_waves} — {end_t:,} / {n_trials:,} paired trials ({time.perf_counter() - t0:.1f}s)",
            )
            snap = build_comparison_snapshot(acc_a, prefs, acc_b, wi_prefs)
            with res_box.container():
                _render_comp_metrics(snap, is_live=not is_last)
        prog_box.empty()
        if snap is not None:
            st.session_state["whatif_comp_res"] = snap
    elif "whatif_comp_res" in st.session_state:
        with res_box.container():
            _render_comp_metrics(st.session_state["whatif_comp_res"], is_live=False)
    st.divider()

def render_whatif_side_column(prefs: dict, allowed_ids: set[int] | None, save_fn) -> None:
    init_whatif_state(prefs)
    wi_rank: list[int] = list(st.session_state["whatif_ranking"])
    n_wi = max(1, len(wi_rank))
    h1, h2, h3 = st.columns([2.0, 1.3, 1.4])
    h1.markdown("#### What-If ROL")
    if h2.button("Reset", key="wi_reset_btn", width="stretch"):
        st.session_state["whatif_ranking"] = [int(x) for x in prefs.get("ranking", [])]
        st.session_state["whatif_t1"], st.session_state["whatif_t2"] = int(prefs.get("tier1_cutoff", 15)), int(prefs.get("tier2_cutoff", 20))
        st.session_state.pop("whatif_comp_res", None)
        save_fn({**prefs, "whatif_ranking": st.session_state["whatif_ranking"], "whatif_t1": st.session_state["whatif_t1"], "whatif_t2": st.session_state["whatif_t2"]})
        st.rerun(scope="fragment")
    if h3.button("Promote to Main", key="wi_promote_btn", width="stretch"):
        promoted = {**deepcopy(prefs), "ranking": wi_rank, "tier1_cutoff": st.session_state["whatif_t1"], "tier2_cutoff": st.session_state["whatif_t2"]}
        promoted["interested_programs"] = list(dict.fromkeys(list(promoted["interested_programs"]) + wi_rank))
        save_fn(promoted)
        st.rerun()

    t1_c, t2_c = st.columns(2)
    wi_t1 = int(t1_c.number_input("What-If Tier 1", 1, n_wi, min(st.session_state["whatif_t1"], n_wi), key="wi_t1_in"))
    wi_t2 = int(t2_c.number_input("What-If Tier 2", wi_t1, n_wi, min(max(wi_t1, st.session_state["whatif_t2"]), n_wi), key="wi_t2_in"))
    if wi_t1 != st.session_state["whatif_t1"] or wi_t2 != st.session_state["whatif_t2"]:
        st.session_state["whatif_t1"], st.session_state["whatif_t2"] = wi_t1, wi_t2
        save_fn({**prefs, "whatif_ranking": wi_rank, "whatif_t1": wi_t1, "whatif_t2": wi_t2})
        st.rerun(scope="fragment")

    def _on_wi_update(nl: list[int]) -> None:
        st.session_state["whatif_ranking"] = nl
        save_fn({**prefs, "whatif_ranking": nl, "whatif_t1": wi_t1, "whatif_t2": wi_t2})
        st.rerun(scope="fragment")

    render_rol_column(
        key_prefix="wi_rol", ranking=wi_rank, t1=wi_t1, t2=wi_t2,
        outcomes=prefs.get("interview_outcomes", {}), allowed_ids=allowed_ids, on_update=_on_wi_update,
    )