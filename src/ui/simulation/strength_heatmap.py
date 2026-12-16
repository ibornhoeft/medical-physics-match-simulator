"""
strength_heatmap.py

Interactive 2D strength matrix with highest Research at the top, dynamic text scaling,
instant click-to-inspect drill-down, and Plotly modebar zoom/reset tools.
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
    font_sz = 12 if max_dim <= 6 else (10 if max_dim <= 8 else (8 if max_dim <= 11 else 7))
    x_labels = [f"{c:.2f}" if max_dim > 7 else f"Clinical = {c:.2f}" for c in c_vals]
    y_labels = [f"{r:.2f}" if max_dim > 7 else f"Research = {r:.2f}" for r in r_vals]

    text_matrix, sx, sy, sc, s_hov = [], [], [], [], []
    for r in r_vals:
        row_txt = []
        for c in c_vals:
            o_val = odds_grid.loc[r, c]
            if pd.isna(o_val):
                row_txt.append("...")
            else:
                rk, iv, tr = rank_grid.loc[r, c], int_grid.loc[r, c], int(trials_grid.loc[r, c])
                rk_str = f"#{rk:.1f}" if pd.notna(rk) else "N/A"
                if max_dim > 10:
                    row_txt.append(f"<b>{o_val:.0f}%</b>")
                elif max_dim > 7:
                    row_txt.append(f"<b>{o_val:.1f}%</b><br>{iv:.1f}i|{rk_str}")
                else:
                    row_txt.append(f"<b>{o_val:.1f}% Match</b><br>{iv:.1f} Int | {rk_str}<br>n={tr:,}")
                sx.append(f"{c:.2f}" if max_dim > 7 else f"Clinical = {c:.2f}")
                sy.append(f"{r:.2f}" if max_dim > 7 else f"Research = {r:.2f}")
                sc.append([round(float(r), 2), round(float(c), 2)])
                s_hov.append(f"<b>R={r:.2f}, C={c:.2f}</b><br>{o_val:.1f}% Match | {iv:.1f} Int | {rk_str}<br>n={tr:,}<br><i>Click to inspect funnel</i>")
        text_matrix.append(row_txt)

    colorscale = "Reds" if color_metric == "Unmatched Risk (%)" else ("Blues" if color_metric == "Avg Interviews" else "Tealgrn")
    fig = go.Figure()
    fig.add_trace(go.Heatmap(
        z=color_grid.to_numpy(dtype=float), x=x_labels, y=y_labels, text=text_matrix,
        texttemplate="%{text}", textfont={"size": font_sz},
        hoverinfo="skip", colorscale=colorscale,
        reversescale=(color_metric == "Avg Matched Rank"), colorbar={"title": color_metric},
    ))
    fig.add_trace(go.Scatter(
        x=sx, y=sy, customdata=sc, text=s_hov, mode="markers",
        marker={"size": max(24, int(380 / max(1, max_dim))), "symbol": "square", "opacity": 0.02, "color": "#14B8A6"},
        hovertemplate="%{text}<extra></extra>", showlegend=False,
    ))
    fig.update_layout(
        height=max(420, min(900, 62 * len(r_vals) + 110)), margin=dict(l=10, r=10, t=35, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis={"side": "top", "title": "Clinical Strength"},
        yaxis={"title": "Research Strength"},
        clickmode="event+select",
        uirevision="strength_matrix_const",
    )

    st.caption("Tip: Click any cell to inspect its full funnel below. Use the top-right chart toolbar to Zoom or Reset Axes.")
    chart_key = "strength_matrix_live" if is_live else "strength_matrix_plot"
    selection = st.plotly_chart(fig, width="stretch", on_select="rerun", selection_mode="points", key=chart_key)
    raw_sel = selection if isinstance(selection, dict) and selection.get("selection", {}).get("points") else st.session_state.get(chart_key, {})
    points = raw_sel.get("selection", {}).get("points", []) if isinstance(raw_sel, dict) else []
    for pt in points:
        cdata = pt.get("customdata")
        if isinstance(cdata, (list, tuple)) and len(cdata) == 2 and isinstance(cdata[0], (int, float)):
            cell = (round(float(cdata[0]), 2), round(float(cdata[1]), 2))
            st.session_state["selected_sweep_cell"] = cell
            break

    with st.expander("View Raw Sweep Table"):
        st.dataframe(sweep_df, width="stretch", hide_index=True)
    return st.session_state.get("selected_sweep_cell")