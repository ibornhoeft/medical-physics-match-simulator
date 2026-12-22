"""
strength_heatmap.py

Interactive 2D strength matrix with highest Research at the top, dynamic text scaling,
instant click-to-inspect drill-down, and Plotly modebar zoom/reset tools.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

def render_strength_heatmap(
    sweep_df: pd.DataFrame, is_live: bool = False, live_step: int = 0
) -> tuple[float, float] | None:
    metric = st.session_state.get("sweep_heatmap_color_metric", "Match Odds (%)")
    grid_kw = dict(index="Research", columns="Clinical", aggfunc="first")
    c_grid = sweep_df.pivot_table(values=metric, **grid_kw).sort_index(ascending=False)
    o_grid = sweep_df.pivot_table(values="Match Odds (%)", **grid_kw).sort_index(ascending=False)
    i_grid = sweep_df.pivot_table(values="Avg Interviews", **grid_kw).sort_index(ascending=False)
    rk_grid = sweep_df.pivot_table(values="Avg Matched Rank", **grid_kw).sort_index(ascending=False)
    tr_grid = sweep_df.pivot_table(values="Total Trials", **grid_kw).sort_index(ascending=False)

    r_vals, c_vals = list(o_grid.index), list(o_grid.columns)
    dim = max(len(r_vals), len(c_vals))
    fsz = 12 if dim <= 6 else (10 if dim <= 8 else (8 if dim <= 11 else 7))
    x_txt = [f"{c:.2f}" if dim > 7 else f"Clinical = {c:.2f}" for c in c_vals]
    y_txt = [f"{r:.2f}" if dim > 7 else f"Research = {r:.2f}" for r in r_vals]

    cells_txt, sx, sy, sc, s_hov = [], [], [], [], []
    for r in r_vals:
        row = []
        for c in c_vals:
            ov = o_grid.loc[r, c]
            if pd.isna(ov):
                row.append("...")
                continue
            rk, iv, tr = rk_grid.loc[r, c], i_grid.loc[r, c], int(tr_grid.loc[r, c])
            rks = f"#{rk:.1f}" if pd.notna(rk) else "N/A"
            row.append(
                f"<b>{ov:.0f}%</b>" if dim > 10 else
                (f"<b>{ov:.1f}%</b><br>{iv:.1f}i|{rks}" if dim > 7 else
                 f"<b>{ov:.1f}% Match</b><br>{iv:.1f} Int | {rks}<br>n={tr:,}")
            )
            sx.append(float(c))
            sy.append(float(r))
            sc.append([round(float(r), 2), round(float(c), 2)])
            s_hov.append(f"<b>R={r:.2f}, C={c:.2f}</b><br>{ov:.1f}% | {iv:.1f} Int | {rks}<br>n={tr:,}")
        cells_txt.append(row)

    cscale = "Reds" if metric == "Unmatched Risk (%)" else ("Blues" if metric == "Avg Interviews" else "Tealgrn")
    fig = go.Figure([
        go.Heatmap(
            z=c_grid.to_numpy(dtype=float), x=c_vals, y=r_vals, text=cells_txt,
            texttemplate="%{text}", textfont={"size": fsz}, hoverinfo="skip",
            colorscale=cscale, reversescale=(metric == "Avg Matched Rank"), colorbar={"title": metric},
        ),
        go.Scatter(
            x=sx, y=sy, customdata=sc, text=s_hov, mode="markers",
            marker={"size": max(24, int(380 / max(1, dim))), "symbol": "square", "opacity": 0.02},
            hovertemplate="%{text}<extra></extra>", showlegend=False,
        ),
    ])
    fig.update_layout(
        height=max(420, min(900, 62 * len(r_vals) + 110)), margin=dict(l=10, r=10, t=35, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        xaxis={"side": "top", "title": "Clinical Strength", "tickvals": c_vals, "ticktext": x_txt},
        yaxis={"title": "Research Strength", "tickvals": r_vals, "ticktext": y_txt},
        clickmode="event+select", uirevision="strength_matrix_const",
    )
    live_active = bool(is_live or st.session_state.get("active_sweep_job"))
    key = f"strength_matrix_live_{live_step}" if live_active else "strength_matrix_plot"
    sel = st.plotly_chart(fig, width="stretch", on_select=("ignore" if live_active else "rerun"), selection_mode="points", key=key)
    raw = sel if isinstance(sel, dict) and sel.get("selection", {}).get("points") else (st.session_state.get(key, {}) if not live_active else {})
    for pt in (raw.get("selection", {}).get("points", []) if isinstance(raw, dict) else []):
        cd = pt.get("customdata")
        if isinstance(cd, (list, tuple)) and len(cd) == 2:
            st.session_state["selected_sweep_cell"] = (round(float(cd[0]), 2), round(float(cd[1]), 2))
            break
    with st.expander("View Raw Sweep Table"):
        st.dataframe(sweep_df, width="stretch", hide_index=True)
    return st.session_state.get("selected_sweep_cell")