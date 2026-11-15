"""
preferences_editor.py

Editable ranking UI using
move up/down controls.

Ranking is the single source of truth.
"""

from pathlib import Path
import json

import streamlit as st

from src.data.program_repository import (
    get_program_names,
)

PREFERENCES_FILE = Path(
    "data/applicants/ian_preferences.json"
)


def load_preferences():
    with open(
        PREFERENCES_FILE,
        "r",
        encoding="utf-8",
    ) as f:
        return json.load(f)


def save_preferences(preferences):
    with open(
        PREFERENCES_FILE,
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(
            preferences,
            f,
            indent=4,
        )


def initialize_session_state():
    if "ranking" not in st.session_state:
        preferences = load_preferences()

        st.session_state["ranking"] = (
            list(
                preferences.get(
                    "ranking",
                    [],
                )
            )
        )


def move_up(index):
    ranking = st.session_state["ranking"]

    if index > 0:
        ranking[index - 1], ranking[index] = (
            ranking[index],
            ranking[index - 1],
        )


def move_down(index):
    ranking = st.session_state["ranking"]

    if index < len(ranking) - 1:
        ranking[index + 1], ranking[index] = (
            ranking[index],
            ranking[index + 1],
        )


def remove_program(index):
    ranking = st.session_state["ranking"]

    if 0 <= index < len(ranking):
        ranking.pop(index)


def persist_current_ranking():
    preferences = load_preferences()

    preferences["ranking"] = (
        st.session_state["ranking"]
    )

    save_preferences(
        preferences
    )


def render_preferences_editor():
    initialize_session_state()

    ranking = st.session_state[
        "ranking"
    ]

    st.subheader(
        "My Ranking List"
    )

    st.metric(
        "Ranked Programs",
        len(ranking),
    )

    st.divider()
    
    st.subheader(
        "Modify Ranking"
    )

    st.markdown(
        (
            "Use the arrow buttons "
            "to reorder programs."
        )
    )

    st.divider()

    st.subheader(
        "Current Ranking"
    )

    if not ranking:

        st.warning(
            "No ranked programs."
        )

    else:

        for index, program in enumerate(
            ranking
        ):

            rank_number = index + 1

            col1, col2, col3, col4, col5 = (
                st.columns(
                    [1, 8, 1, 1, 2]
                )
            )

            with col1:
                st.write(
                    f"**{rank_number}**"
                )

            with col2:
                st.write(
                    program
                )

            with col3:
                if st.button(
                    "↑",
                    key=f"up_{index}",
                    disabled=(
                        index == 0
                    ),
                ):
                    move_up(
                        index
                    )

                    persist_current_ranking()

                    st.rerun()

            with col4:
                if st.button(
                    "↓",
                    key=f"down_{index}",
                    disabled=(
                        index
                        == len(ranking) - 1
                    ),
                ):
                    move_down(
                        index
                    )

                    persist_current_ranking()

                    st.rerun()

            with col5:
                if st.button(
                    "Remove",
                    key=f"remove_{index}",
                ):
                    removed_program = (
                        program
                    )

                    remove_program(
                        index
                    )

                    persist_current_ranking()

                    st.success(
                        f"Removed "
                        f"{removed_program}"
                    )

                    st.rerun()

    st.divider()

    available_programs = [
        p
        for p in get_program_names()
        if p not in ranking
    ]

    if available_programs:

        program_to_add = (
            st.selectbox(
                "Program To Add",
                available_programs,
            )
        )

        if st.button(
            "Add Program",
            use_container_width=True,
        ):
            ranking.append(
                program_to_add
            )

            persist_current_ranking()

            st.success(
                f"Added {program_to_add}"
            )

            st.rerun()

        st.divider()

    if st.button(
        "Save Preferences",
        type="primary",
        use_container_width=True,
    ):
        persist_current_ranking()

        st.success(
            "Preferences saved."
        )