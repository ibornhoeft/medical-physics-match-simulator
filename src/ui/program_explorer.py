"""
program_explorer.py
"""

import streamlit as st

from src.data.program_repository import (
    load_programs_dataframe,
)


def render_program_explorer():

    df = (
        load_programs_dataframe()
    )

    st.subheader(
        "Program Explorer"
    )

    track_options = sorted(
        df["track"]
        .dropna()
        .unique()
        .tolist()
    )

    selected_tracks = (
        st.multiselect(
            "Track",
            track_options,
            default=track_options,
        )
    )

    prestige_min = (
        st.slider(
            "Minimum Prestige",
            min_value=1,
            max_value=5,
            value=1,
        )
    )

    research_min = (
        st.slider(
            "Minimum Research Activity",
            min_value=1,
            max_value=5,
            value=1,
        )
    )

    match_only = (
        st.checkbox(
            "Match Programs Only",
            value=False,
        )
    )

    filtered = df.copy()

    filtered = filtered[
        filtered["track"]
        .isin(selected_tracks)
    ]

    filtered = filtered[
        filtered["prestige"]
        >= prestige_min
    ]

    filtered = filtered[
        filtered["research_activity"]
        >= research_min
    ]

    if match_only:

        filtered = filtered[
            filtered["match_program"]
        ]

    st.dataframe(
        filtered,
        width="stretch",
    )