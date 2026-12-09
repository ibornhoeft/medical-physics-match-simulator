"""
explorer_view.py

Unified Program Explorer, Application Tracker, and North America Map.
"""

import streamlit as st

from src.data.program_repository import load_programs_dataframe
from src.ui.programs.preferences_editor import load_preferences
from src.ui.programs.program_map import render_program_map
from src.ui.programs.table_editor import (
    PIPELINE_STATUSES,
    render_program_table_editor,
    resolve_program_status,
)


def render_program_explorer() -> None:
    st.subheader("Program Explorer & Application Tracker")
    st.caption(
        "Track every program from Interested through Applied, Invited, Interviewed, Ranked, or Rejected, "
        "and explore programs geographically."
    )

    df = load_programs_dataframe()
    if "program_id" not in df.columns:
        df["program_id"] = df.index.astype(int)
    df["program_id"] = df["program_id"].astype(int)

    prefs = load_preferences()
    df["CurrentStatus"] = df["program_id"].map(lambda pid: resolve_program_status(int(pid), prefs))

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Interested / Active", int((df["CurrentStatus"] != "Not Interested").sum()))
    m2.metric("Applied", int(df["CurrentStatus"].isin(["Applied", "Invited", "Interviewed", "Ranked", "Interviewed and then Rejected", "Rejected Outright", "Ghosted"]).sum()))
    m3.metric("Invited / Interviewed", int(df["CurrentStatus"].isin(["Invited", "Interviewed", "Ranked", "Interviewed and then Rejected"]).sum()))
    m4.metric("In Match ROL", len(prefs.get("ranking", [])))

    f1, f2, f3, f4 = st.columns([1.8, 1.4, 2.2, 1.8])
    track_options = sorted(df["track"].dropna().unique().tolist())
    selected_tracks = f1.multiselect("Track", track_options, default=track_options)
    match_filter = f2.selectbox("Program Type", ["All Programs", "Match Only (2027)", "Non-Match Only (2027)"])
    status_filter = f3.multiselect("Pipeline Status", options=PIPELINE_STATUSES, default=PIPELINE_STATUSES)
    search_text = f4.text_input("Search Program Name", value="")

    hide_not_interested = st.checkbox('Hide "Not Interested" programs', value=False)

    filtered = df[df["track"].isin(selected_tracks)].copy()
    if "match_code_2027" in filtered.columns:
        if match_filter == "Match Only (2027)":
            filtered = filtered[filtered["match_code_2027"].notna()]
        elif match_filter == "Non-Match Only (2027)":
            filtered = filtered[filtered["match_code_2027"].isna()]

    if hide_not_interested:
        filtered = filtered[filtered["CurrentStatus"] != "Not Interested"]
    if status_filter:
        filtered = filtered[filtered["CurrentStatus"].isin(status_filter)]
    if search_text.strip():
        filtered = filtered[filtered["program_name"].str.contains(search_text.strip(), case=False, na=False)]

    if filtered.empty:
        st.info("No programs match your current filters.")
        return

    with st.expander("Interactive Program Map (North America)", expanded=True):
        render_program_map(filtered, prefs)

    render_program_table_editor(filtered, prefs)