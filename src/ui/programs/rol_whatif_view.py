"""
rol_whatif_view.py

Top-mounted paired comparison bar with initial SQLite pool loading, live progress, and persistent What-If ROL.
"""

from copy import deepcopy
import streamlit as st

from src.data.database import compute_config_hash, load_pooled_results
from src.models.config import SimulationConfig
from src.simulation.simulation import run_paired_simulation
from src.ui.programs.rol_list_widget import render_rol_column
from src.ui.programs.rol_whatif_engine import build_comparison_snapshot, make_empty_acc, prepare_paired_config, update_acc

def init_whatif_state(prefs: dict) -> None:
    if "whatif_ranking" not in st.session_state:
        st.session_state["whatif_ranking"] = [int(x) for x in prefs.get("whatif_ranking", prefs.get("ranking", []))]
        st.session_state["whatif_t1"] = int(prefs.get("whatif_t1", prefs.get("tier1_cutoff", 15)))
        st.session_state["whatif_t2"] = int(prefs.get("whatif_t2", prefs.get("tier2_cutoff", 20)))

def _acc_from_pool(pooled: dict | None) -> dict:
    acc = make_empty_acc()
    if not pooled:
        return acc
    t = int(pooled["trials"])
    acc["trials"], acc["matches"] = t, int(pooled["matches"])
    acc["interviews"] = float(pooled["average_interviews"]) * t
    acc["ranks"] = list(pooled.get("matched_ranks_list", []))
    acc["m_progs"].update({int(k): v for k, v in pooled.get("matched_programs", {}).items()})
    acc["i_progs"].update({int(k): v for k, v in pooled.get("interviewed_programs", {}).items()})
    return acc

def _render_comp_metrics(res: dict, is_live: bool = False) -> None:
    bm, wm = res["base_m"], res["wi_m"]
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Overall Match", f"{wm['match_pct']:.1f}%", f"{wm['match_pct'] - bm['match_pct']:+.1f}%")
    m2.metric("Tier 1 (All Trials)", f"{wm['t1_pct']:.1f}%", f"{wm['t1_pct'] - bm['t1_pct']:+.1f}%")
    m3.metric("Tier 2 (All Trials)", f"{wm['t2_pct']:.1f}%", f"{wm['t2_pct'] - bm['t2_pct']:+.1f}%")
    m4.metric("Safety (All Trials)", f"{wm['safety_pct']:.1f}%", f"{wm['safety_pct'] - bm['safety_pct']:+.1f}%")
    if wm["avg_rank"] is not None and bm["avg_rank"] is not None:
        m5.metric("Avg Rank (Matched)", f"#{wm['avg_rank']:.1f}", f"{wm['avg_rank'] - bm['avg_rank']:+.1f}", delta_color="inverse")
    if not is_live:
        with st.expander("Paired Program-by-Program Match Delta Table", expanded=True):
            st.dataframe(res["delta_df"], width="stretch", hide_index=True)

def render_whatif_top_bar(prefs: dict, current_cfg: SimulationConfig | None) -> None:
    init_whatif_state(prefs)
    c1, c2 = st.columns([1.1, 2.9])
    n_trials = int(c1.number_input("Comparison Trials", 50, 2000, 250, 50, key="wi_trials"))
    c2.write("")
    run_comp = c2.button("Run Paired Side-by-Side Comparison", type="primary", key="wi_run_btn")
    prog_box, res_box = st.empty(), st.empty()

    if run_comp:
        wi_prefs = {**deepcopy(prefs), "ranking": list(st.session_state["whatif_ranking"]),
                    "tier1_cutoff": int(st.session_state["whatif_t1"]), "tier2_cutoff": int(st.session_state["whatif_t2"])}
        cfg = prepare_paired_config(current_cfg or SimulationConfig(), prefs)
        h_a, _ = compute_config_hash(cfg, prefs, personalized=True)
        h_b, _ = compute_config_hash(cfg, wi_prefs, personalized=True)
        acc_a, acc_b = _acc_from_pool(load_pooled_results(h_a)), _acc_from_pool(load_pooled_results(h_b))
        if acc_a["trials"] > 0 and acc_b["trials"] > 0:
            with res_box.container():
                _render_comp_metrics(build_comparison_snapshot(acc_a, prefs, acc_b, wi_prefs), is_live=True)

        bar = prog_box.progress(0, text=f"Running paired trials: 0 / {n_trials}...")
        step = max(25, n_trials // 10)
        for t in range(n_trials):
            ra, rb = run_paired_simulation(cfg, prefs, wi_prefs)
            update_acc(acc_a, ra)
            update_acc(acc_b, rb)
            if (t + 1) % step == 0 or (t + 1) == n_trials:
                bar.progress((t + 1) / n_trials, text=f"Paired trials: {t + 1} / {n_trials}")
                snap = build_comparison_snapshot(acc_a, prefs, acc_b, wi_prefs)
                with res_box.container():
                    _render_comp_metrics(snap, is_live=(t + 1) < n_trials)
        prog_box.empty()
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