"""
program_map.py

Interactive North America residency program map for both Program Explorer
(pipeline status) and Simulation Results (match probability heatmap).
"""

import pandas as pd
import plotly.express as px
import streamlit as st


def render_program_map(
    df: pd.DataFrame,
    prefs: dict,
    sim_res: dict | None = None,
) -> None:
    if "latitude" not in df.columns or "longitude" not in df.columns:
        st.info("Run `python scripts/build_program_database.py` to populate program coordinates.")
        return

    geo_df = df[df["latitude"].notna() & df["longitude"].notna()].copy()
    if geo_df.empty:
        return

    ranking_set = set(prefs.get("ranking", []))
    applied_set = set(prefs.get("applied_programs", []))
    interested_set = set(prefs.get("interested_programs", []))

    def _status(name: str) -> str:
        if name in ranking_set:
            return "In Match ROL"
        if name in applied_set:
            return "Applied"
        if name in interested_set:
            return "Interested"
        return "Other"

    geo_df["Status"] = geo_df["program_name"].map(_status)
    geo_df["Positions"] = geo_df.get("positions_2027", 0).fillna(0).astype(int)

    if sim_res is not None and not sim_res.get("calibration_mode", False):
        n_trials = max(1, int(sim_res["trials"]))
        matched_map = sim_res.get("matched_programs", {})
        int_map = sim_res.get("interviewed_programs", {})

        geo_df = geo_df[geo_df["program_name"].isin(ranking_set)].copy()
        if geo_df.empty:
            return

        geo_df["Match %"] = geo_df["program_name"].map(
            lambda n: round(100.0 * matched_map.get(n, 0) / n_trials, 1)
        )
        geo_df["Interview %"] = geo_df["program_name"].map(
            lambda n: round(100.0 * int_map.get(n, 0) / n_trials, 1)
        )
        geo_df["Marker Size"] = geo_df["Match %"].clip(lower=1.0)

        fig = px.scatter_geo(
            geo_df,
            lat="latitude",
            lon="longitude",
            color="Match %",
            size="Marker Size",
            hover_name="program_name",
            hover_data={
                "track": True,
                "Positions": True,
                "Interview %": True,
                "Match %": True,
                "latitude": False,
                "longitude": False,
                "Marker Size": False,
            },
            color_continuous_scale="Tealgrn",
            scope="north america",
            title="Simulated Match Probability Heatmap (2027 ROL)",
        )
    else:
        fig = px.scatter_geo(
            geo_df,
            lat="latitude",
            lon="longitude",
            color="Status",
            hover_name="program_name",
            hover_data={
                "track": True,
                "Positions": True,
                "Status": True,
                "latitude": False,
                "longitude": False,
            },
            color_discrete_map={
                "In Match ROL": "#14B8A6",
                "Applied": "#3B82F6",
                "Interested": "#F59E0B",
                "Other": "#64748B",
            },
            scope="north america",
            title="North America Residency Programs",
        )

    fig.update_geos(
        showland=True,
        landcolor="rgba(128, 128, 128, 0.14)",
        showlakes=True,
        lakecolor="rgba(128, 128, 128, 0.06)",
        showcountries=True,
        countrycolor="rgba(128, 128, 128, 0.35)",
        showsubunits=True,
        subunitcolor="rgba(128, 128, 128, 0.25)",
        bgcolor="rgba(0,0,0,0)",
    )
    fig.update_layout(
        margin=dict(l=0, r=0, t=40, b=0),
        height=480,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)