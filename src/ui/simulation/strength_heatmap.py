"""
strength_heatmap.py

Interactive 2D strength matrix with highest Research at the top and reliable click drill-down.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def render_strength_heatmap(
    sweep_df: pd.DataFrame,
    is_live: bool = False,
    live_step: int = 0,
) -> tuple[float, float] | None:
    color_metric = st.session_state.get("sweep_heatmap_color_metric", "Match Odds (%)")
    color_grid = sweep_df.pivot(index="Research", columns="Clinical", values=color_metric).sort_index(ascending=False)
    odds_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Match Odds (%)").sort_index(ascending=False)
    int_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Avg Interviews").sort_index(ascending=False)
    rank_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Avg Matched Rank").sort_index(ascending=False)
    trials_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Total Trials").sort_index(ascending=False)

    r_vals, c_vals = list(odds_grid.index), list(odds_grid.columns)
    x_labels = [f"Clinical = {c:.2f}" for c in c_vals]
    y_labels = [f"Research = {r:.2f}" for r in r_vals]

    text_matrix, scatter_x, scatter_y, scatter_custom = [], [], [], []
    for r in r_vals:
        row_txt = []
        for c in c_vals:
            o_val = odds_grid.loc[r, c]
            if pd.isna(o_val):
                row_txt.append("Pending...")
            else:
                rk = rank_grid.loc[r, c]
                rk_str = f"#{rk:.1f}" if pd.notna(rk) else "N/A"
                row_txt.append(f"<b>{o_val:.1f}% Match</b><br>{int_grid.loc[r, c]:.1f} Int | {rk_str}<br>n={int(trials_grid.loc[r, c]):,}")
                scatter_x.append(f"Clinical = {c:.2f}")
                scatter_y.append(f"Research = {r:.2f}")
                scatter_custom.append([round(float(r), 2), round(float(c), 2)])
        text_matrix.append(row_txt)

    colorscale = "Reds" if color_metric == "Unmatched Risk (%)" else ("Blues" if color_metric == "Avg Interviews" else "Tealgrn")
    reversescale = color_metric == "Avg Matched Rank"

    fig = go.Figure()
    fig.add_trace(
        go.Heatmap(
            z=color_grid.to_numpy(dtype=float), x=x_labels, y=y_labels,
            text=text_matrix, texttemplate="%{text}", textfont={"size": 12},
            colorscale=colorscale, reversescale=reversescale, hoverinfo="skip",
            colorbar={"title": color_metric},
        )
    )
    fig.add_trace(
        go.Scatter(
            x=scatter_x, y=scatter_y, customdata=scatter_custom, mode="markers",
            marker={"size": 65, "symbol": "square", "opacity": 0.02, "color": "#14B8A6"},
            hovertemplate="<b>%{y}</b><br><b>%{x}</b><br>Click to inspect full funnel<extra></extra>",
            showlegend=False,
        )
    )
    fig.update_layout(
        height=max(320, 85 * len(r_vals) + 110),
        margin=dict(l=10, r=10, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis={"side": "top"}, yaxis={"autorange": "reversed"}, clickmode="event+select",
    )

    if is_live:
        st.plotly_chart(fig, width="stretch", key=f"strength_matrix_plot_live_{live_step}")
        return None

    selection = st.plotly_chart(fig, width="stretch", on_select="rerun", selection_mode="points", key="strength_matrix_plot")
    points = selection.get("selection", {}).get("points", []) if isinstance(selection, dict) else []
    if points:
        cdata = points[0].get("customdata")
        if isinstance(cdata, (list, tuple)) and len(cdata) == 2:
            cell = (round(float(cdata[0]), 2), round(float(cdata[1]), 2))
            st.session_state["selected_sweep_cell"] = cell
            st.session_state["sweep_inspect_selectbox"] = cell

    with st.expander("View Raw Sweep Table"):
        st.dataframe(sweep_df, width="stretch", hide_index=True)

    return st.session_state.get("selected_sweep_cell")