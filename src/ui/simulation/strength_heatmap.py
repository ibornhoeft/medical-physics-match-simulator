"""
strength_heatmap.py

Theme-adaptive 2D HTML heatmap for two-factor strength sensitivity sweeps.
"""

import numpy as np
import pandas as pd
import streamlit as st


def render_strength_heatmap(sweep_df: pd.DataFrame) -> None:
    st.markdown("#### 2D Strength Matrix & Heatmap")
    color_metric = st.selectbox(
        "Color Heatmap By",
        options=("Match Odds (%)", "Avg Interviews", "Avg Matched Rank", "Unmatched Risk (%)"),
        key="sweep_heatmap_color_metric",
    )

    color_grid = sweep_df.pivot(index="Research", columns="Clinical", values=color_metric).sort_index(ascending=False)
    odds_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Match Odds (%)").sort_index(ascending=False)
    int_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Avg Interviews").sort_index(ascending=False)
    rank_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Avg Matched Rank").sort_index(ascending=False)
    trials_grid = sweep_df.pivot(index="Research", columns="Clinical", values="Total Trials").sort_index(ascending=False)

    display_grid = pd.DataFrame(index=odds_grid.index, columns=odds_grid.columns, dtype=object)
    for r_idx in odds_grid.index:
        for c_idx in odds_grid.columns:
            rk_val = rank_grid.loc[r_idx, c_idx]
            rk_str = f"#{rk_val:.1f}" if pd.notna(rk_val) else "N/A"
            display_grid.loc[r_idx, c_idx] = (
                f"<b>{odds_grid.loc[r_idx, c_idx]:.1f}% Match</b><br>"
                f"<span style='font-size:0.84em; opacity:0.88;'>"
                f"{int_grid.loc[r_idx, c_idx]:.1f} Int | {rk_str} | n={int(trials_grid.loc[r_idx, c_idx]):,}</span>"
            )

    row_labels = [f"Research = {r:.2f}" for r in display_grid.index]
    col_labels = [f"Clinical = {c:.2f}" for c in display_grid.columns]
    display_grid.index = color_grid.index = row_labels
    display_grid.columns = color_grid.columns = col_labels

    vals = color_grid.to_numpy(dtype=float)
    v_min, v_max = float(np.nanmin(vals)), float(np.nanmax(vals))
    span = max(1e-9, v_max - v_min)
    rgb = {"Avg Interviews": "2, 132, 199", "Unmatched Risk (%)": "220, 38, 38"}.get(color_metric, "22, 163, 74")
    invert = color_metric == "Avg Matched Rank"

    def _shade(_df: pd.DataFrame) -> pd.DataFrame:
        styles = pd.DataFrame("", index=_df.index, columns=_df.columns)
        for r_name in _df.index:
            for c_name in _df.columns:
                raw = color_grid.loc[r_name, c_name]
                norm = 0.0 if pd.isna(raw) else (float(raw) - v_min) / span
                if invert and not pd.isna(raw):
                    norm = 1.0 - norm
                alpha = 0.08 if pd.isna(raw) else (0.10 + 0.36 * norm)
                styles.loc[r_name, c_name] = f"background-color: rgba({rgb}, {alpha:.3f}); color: var(--text-color);"
        return styles

    styled = (
        display_grid.style.apply(_shade, axis=None)
        .set_properties(**{"text-align": "center", "padding": "10px 14px", "border": "1px solid rgba(128,128,128,0.28)", "line-height": "1.35"})
        .set_table_styles([
            {"selector": "th", "props": [("background-color", "var(--secondary-background-color)"), ("color", "var(--text-color)"), ("font-weight", "600"), ("padding", "8px 12px"), ("border", "1px solid rgba(128,128,128,0.28)"), ("text-align", "center")]},
            {"selector": "table", "props": [("background-color", "transparent"), ("border-collapse", "collapse"), ("width", "100%"), ("margin-bottom", "12px")]},
        ])
    )
    st.markdown(styled.to_html(), unsafe_allow_html=True)
    with st.expander("View Raw Sweep Table"):
        st.dataframe(sweep_df, width="stretch", hide_index=True)