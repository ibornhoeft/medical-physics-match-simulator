"""
simulation_results_view.py

Renders summary metrics, customizable rank-tier odds, program funnel table,
and the geographic match probability heatmap.
"""

from collections import Counter
import pandas as pd
import streamlit as st

from src.data.program_loader import load_programs
from src.data.program_repository import load_programs_dataframe
from src.ui.programs.program_map import render_program_map


def render_simulation_results(sim_res: dict, prefs: dict) -> None:
    n_trials = sim_res["trials"]
    match_prob = sim_res["match_probability"]
    unmatched_prob = 1.0 - match_prob

    st.divider()
    if sim_res.get("pooled_run_count", 1) > 1:
        st.caption(
            f"Showing pooled results across **{sim_res['pooled_run_count']} runs** "
            f"(**{n_trials:,} total trials**, hash `{sim_res.get('config_hash', '')[:10]}`)"
        )
    else:
        st.caption(f"Showing **{n_trials:,} trials** (hash `{sim_res.get('config_hash', '')[:10]}`)")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overall Match Odds", f"{100 * match_prob:.1f}%")
    c2.metric("Unmatched Risk", f"{100 * unmatched_prob:.1f}%")
    c3.metric("Avg Interviews", f"{sim_res['average_interviews']:.2f}")
    avg_rank = sim_res["average_matched_rank"]
    c4.metric("Avg Matched Rank", f"#{avg_rank:.1f}" if avg_rank is not None else "N/A")

    if sim_res["calibration_mode"]:
        dest_rows = [
            {"Program": prog, "Probability": round(100 * count / n_trials, 2)}
            for prog, count in Counter(sim_res["matched_programs"]).most_common()
        ]
        st.subheader("Simulated Match Destinations")
        st.dataframe(pd.DataFrame(dest_rows), width="stretch", hide_index=True)
        return

    ranked_list = prefs.get("ranking", [])
    t1 = int(prefs.get("tier1_cutoff", 15))
    t2 = int(prefs.get("tier2_cutoff", 20))
    ranks_won = sim_res["matched_ranks_list"]

    t1_prob = sum(1 for r in ranks_won if r <= t1) / n_trials
    t2_prob = sum(1 for r in ranks_won if t1 < r <= t2) / n_trials
    safety_prob = max(0.0, match_prob - t1_prob - t2_prob)
    s_start, s_end = t2 + 1, len(ranked_list)
    s_label = (
        "Safety (None)"
        if s_start > s_end
        else (f"Safety (Rank {s_end})" if s_start == s_end else f"Safety (Ranks {s_start}–{s_end})")
    )

    st.subheader("Cumulative Odds by Customizable Rank Tier")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric(f"Tier 1 (Ranks 1–{t1})", f"{100 * t1_prob:.1f}%")
    m2.metric(f"Tier 2 (Ranks {t1 + 1}–{t2})", f"{100 * t2_prob:.1f}%")
    m3.metric(s_label, f"{100 * safety_prob:.1f}%")
    m4.metric("Unmatched", f"{100 * unmatched_prob:.1f}%")

    st.subheader("Program-by-Program Funnel & Cumulative Safety Curve")
    prog_meta = {p.name: p for p in load_programs(year=sim_res["year"], match_only=False).values()}
    funnel_rows, cum_prob = [], 0.0
    for idx, prog_name in enumerate(ranked_list, start=1):
        int_prob = sim_res["interviewed_programs"].get(prog_name, 0) / n_trials
        m_prob = sim_res["matched_programs"].get(prog_name, 0) / n_trials
        cum_prob += m_prob
        meta = prog_meta.get(prog_name)
        funnel_rows.append(
            {
                "Rank": idx,
                "Program": prog_name,
                "Track": meta.track if meta else "-",
                "Positions": meta.positions if meta else 0,
                "PhD Only": "Yes" if (meta and getattr(meta, "phd_required", False)) else "No",
                "Interview %": round(100 * int_prob, 1),
                "Match %": round(100 * m_prob, 1),
                "Cumulative Match %": round(100 * cum_prob, 1),
            }
        )

    funnel_df = pd.DataFrame(funnel_rows)
    if not funnel_df.empty:
        funnel_df.to_csv("data/outputs/ranking_simulations/streamlit_funnel.csv", index=False)
        st.line_chart(funnel_df.set_index("Rank")["Cumulative Match %"])
        st.dataframe(funnel_df, width="stretch", hide_index=True)
        st.subheader("Geographic Match Probability Heatmap")
        render_program_map(load_programs_dataframe(), prefs, sim_res=sim_res)