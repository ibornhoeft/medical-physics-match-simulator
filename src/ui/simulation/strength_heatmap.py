"""
strength_heatmap.py

Interactive 2D strength matrix with native Plotly drag-to-zoom (double-click to reset),
dynamic text scaling, and live click drill-down.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

def render_strength_heatmap(sweep_df: pd.DataFrame, is_live: bool = False, live_step: int = 0) -> tuple[float, float] | None:
    color_metric = st.session_state.get("sweep_heatmap_color_metric", "Match Odds (%)")
    color_grid = sweep_df.pivot(index="Research", columns="Clinical", values=color_metric).sort_index(ascending=False)
    odds_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Match Odds (%)").sort_index(ascending=False)
    int_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Avg Interviews").sort_index(ascending=False)
    rank_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Avg Matched Rank").sort_index(ascending=False)
    trials_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Total Trials").sort_index(ascending=False)

    r_vals, c_vals = list(odds_grid.index), list(odds_grid.columns)
    max_dim = max(len(r_vals), len(c_vals))
    show_text = max_dim <= 11
    font_sz = 12 if max_dim <= 6 else (10 if max_dim <= 8 else 8)
    x_labels = [f"{c:.2f}" if max_dim > 7 else f"Clinical = {c:.2f}" for c in c_vals]
    y_labels = [f"{r:.2f}" if max_dim > 7 else f"Research = {r:.2f}" for r in r_vals]

    text_matrix, hover_matrix, sx, sy, sc = [], [], [], [], []
    for r in r_vals:
        row_txt, row_hov = [], []
        for c in c_vals:
            o_val = odds_grid.loc[r, c]
            if pd.isna(o_val):
                row_txt.append("..." if show_text else "")
                row_hov.append(f"R={r:.2f}, C={c:.2f}: Pending")
            else:
                rk, iv, tr = rank_grid.loc[r, c], int_grid.loc[r, c], int(trials_grid.loc[r, c])
                rk_str = f"#{rk:.1f}" if pd.notna(rk) else "N/A"
                row_hov.append(f"<b>R={r:.2f}, C={c:.2f}</b><br>{o_val:.1f}% Match | {iv:.1f} Int | {rk_str}<br>n={tr:,}")
                row_txt.append((f"<b>{o_val:.1f}%</b><br>{iv:.1f}i|{rk_str}" if max_dim > 7 else f"<b>{o_val:.1f}% Match</b><br>{iv:.1f} Int | {rk_str}<br>n={tr:,}") if show_text else "")
                sx.append(f"{c:.2f}" if max_dim > 7 else f"Clinical = {c:.2f}")
                sy.append(f"{r:.2f}" if max_dim > 7 else f"Research = {r:.2f}")
                sc.append([round(float(r), 2), round(float(c), 2)])
        text_matrix.append(row_txt)
        hover_matrix.append(row_hov)

    colorscale = "Reds" if color_metric == "Unmatched Risk (%)" else ("Blues" if color_metric == "Avg Interviews" else "Tealgrn")
    fig = go.Figure()
    fig.add_trace(go.Heatmap(
        z=color_grid.to_numpy(dtype=float), x=x_labels, y=y_labels, text=text_matrix, customdata=hover_matrix,
        texttemplate="%{text}" if show_text else None, textfont={"size": font_sz},
        hovertemplate="%{customdata}<extra></extra>", colorscale=colorscale,
        reversescale=(color_metric == "Avg Matched Rank"), colorbar={"title": color_metric},
    ))
    fig.add_trace(go.Scatter(
        x=sx, y=sy, customdata=sc, mode="markers",
        marker={"size": max(24, int(360 / max(1, max_dim))), "symbol": "square", "opacity": 0.02, "color": "#14B8A6"},
        hoverinfo="skip", showlegend=False,
    ))
    fig.update_layout(
        height=max(380, min(840, 68 * len(r_vals) + 110)), margin=dict(l=10, r=10, t=35, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis={"side": "top", "title": "Clinical Strength"}, yaxis={"autorange": "reversed", "title": "Research Strength"},
        dragmode="zoom", clickmode="event+select",
    )

    st.caption("Tip: Click any cell to inspect its full funnel below. Drag across any region to zoom in; double-click to reset zoom.")
    chart_key = f"strength_matrix_live_{live_step}" if is_live else "strength_matrix_plot"
    selection = st.plotly_chart(fig, width="stretch", on_select="rerun", selection_mode="points", key=chart_key)
    points = selection.get("selection", {}).get("points", []) if isinstance(selection, dict) else []
    if points and isinstance(points[0].get("customdata"), (list, tuple)) and len(points[0]["customdata"]) == 2:
        cell = (round(float(points[0]["customdata"][0]), 2), round(float(points[0]["customdata"][1]), 2))
        st.session_state["selected_sweep_cell"] = cell
        st.session_state["sweep_inspect_selectbox"] = cell

    with st.expander("View Raw Sweep Table"):
        st.dataframe(sweep_df, width="stretch", hide_index=True)
    return st.session_state.get("selected_sweep_cell")