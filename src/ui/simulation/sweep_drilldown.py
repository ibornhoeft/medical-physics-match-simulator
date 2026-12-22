"""
sweep_drilldown.py

Renders a collapsible Bayesian posterior-weighted sweep summary + full weighted funnel/map,
the 2D/1D sweep display, and click-to-inspect single-cell drill-down.
"""

import pandas as pd
import streamlit as st
from src.analysis.bayesian_strength import (
    build_posterior_weighted_snapshot,
    compute_posterior_weighted_sweep,
    estimate_expected_applicants,
    run_bayesian_strength_grid,
)
from src.data.program_loader import load_programs
from src.models.config import SimulationConfig
from src.ui.simulation.results_view import render_simulation_results
from src.ui.simulation.strength_heatmap import render_strength_heatmap

def _render_posterior_sweep_expander(df: pd.DataFrame, cell_results: dict, prefs: dict) -> None:
    outcomes = {int(k): v for k, v in prefs.get("interview_outcomes", {}).items() if v in ("Invited", "Rejected", "Ghosted")}
    if not outcomes or not cell_results:
        return
    cfg = SimulationConfig()
    cfg.program_weight_overrides = dict(prefs.get("program_weight_overrides", {}))
    all_progs = load_programs(year=2027, match_only=False)
    name_to_prog = {p.name: p for p in all_progs.values()}
    rows = []
    for pid, out_val in outcomes.items():
        p_obj = next((p for p in all_progs.values() if p.program_id == pid), None)
        if p_obj:
            ipp = 3.2 if "ut southwestern" in p_obj.name.lower() else (3.5 if not p_obj.match_program else cfg.interviews_per_position)
            rows.append({"Program": p_obj.name, "Outcome": out_val, "Interviews / Slot": ipp, "Est. Apps": estimate_expected_applicants(p_obj, cfg)})
    if not rows:
        return

    post_res = run_bayesian_strength_grid(pd.DataFrame(rows), name_to_prog, cfg, use_flat_prior=True)
    w_stats = compute_posterior_weighted_sweep(df, post_res)
    w_snapshot = build_posterior_weighted_snapshot(cell_results, post_res)
    if not w_stats or not w_snapshot:
        return

    label = "📊 Bayesian Posterior-Weighted Overall Expectations"
    with st.expander(label, expanded=False):
        st.caption(
            f"Posterior-Weighted Expectations across Sweep "
            f"(centered at R={post_res['r_mean']:.2f}, C={post_res['c_mean']:.2f} → {w_stats['weighted_match_odds']:.1f}% Match Odds)"
        )
        m1, m2, m3 = st.columns(3)
        m1.metric(
            "Posterior-Weighted Match Odds",
            f"{w_stats['weighted_match_odds']:.1f}%",
            f"80% R: {post_res['r_low']:.2f}–{post_res['r_high']:.2f} | C: {post_res['c_low']:.2f}–{post_res['c_high']:.2f}",
            delta_color="off",
        )
        m2.metric("Expected Interviews", f"{w_stats['weighted_interviews']:.1f}")
        if pd.notna(w_stats["weighted_rank"]):
            m3.metric("Expected Matched Rank", f"#{w_stats['weighted_rank']:.1f}")
        render_simulation_results(w_snapshot, prefs, key_prefix="sweep_weighted_overall")

def render_sweep_results_and_drilldown(
    df: pd.DataFrame, cell_results: dict, prefs: dict, is_live: bool = False, live_step: int = 0
) -> None:
    if df.empty:
        return
    suffix = f"_live_{live_step}" if is_live else ""
    if not is_live:
        _render_posterior_sweep_expander(df, cell_results, prefs)
    if df["Research"].nunique() > 1 and df["Clinical"].nunique() > 1:
        selected = render_strength_heatmap(df, is_live=is_live, live_step=live_step)
    else:
        st.line_chart(df.set_index("Profile")["Match Odds (%)"])
        st.dataframe(df, width="stretch", hide_index=True)
        selected = st.session_state.get("selected_sweep_cell")

    if not cell_results:
        return
    cells = list(cell_results.keys())
    idx = cells.index(selected) if selected in cells else 0
    chosen = st.selectbox(
        "Inspect Detailed Funnel & Map for Strength Point",
        options=cells, index=idx, key=f"sweep_cell_picker{suffix}",
        format_func=lambda rc: f"Research = {rc[0]:.2f}, Clinical = {rc[1]:.2f}",
    )
    if not is_live and chosen != selected:
        st.session_state["selected_sweep_cell"] = chosen
    if chosen in cell_results:
        st.markdown(f"#### Detailed Breakdown for Research = {chosen[0]:.2f}, Clinical = {chosen[1]:.2f}")
        render_simulation_results(cell_results[chosen], prefs, key_prefix=f"sweep_drilldown{suffix}", is_live=is_live)