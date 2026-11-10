"""
preferences_editor.py

Editable ranking/application UI.
"""

from pathlib import Path
import json

import pandas as pd
import streamlit as st

from src.data.program_repository import (
    get_program_names,
)

PREFERENCES_FILE = (
    Path(
        "data/applicants/ian_preferences.json"
    )
)

def build_rank_dataframe(
    ranking,
):

    rows = []

    for idx, program in enumerate(
        ranking,
        start=1,
    ):

        rows.append(
            {
                "Rank": idx,
                "Program": program,
            }
        )

    return pd.DataFrame(
        rows
    )

def render_preferences_editor():

    with open(
        PREFERENCES_FILE,
        "r",
        encoding="utf-8",
    ) as f:

        preferences = json.load(
            f
        )

    st.subheader(
        "My Ranking List"
    )

    # applications = (
    #     preferences[
    #         "applications"
    #     ]
    # )

    rankings = (
        preferences[
            "ranking"
        ]
    )

    # st.metric(
    #     "Applications",
    #     len(
    #         applications
    #     )
    # )

    st.metric(
        "Ranked Programs",
        len(
            rankings
        )
    )

    # st.subheader(
    #     "Applications"
    # )

    # applications_df = (
    #     pd.DataFrame(
    #         {
    #             "Program":
    #             preferences[
    #                 "applications"
    #             ]
    #         }
    #     )
    # )

    # edited_applications = (
    #     st.data_editor(
    #         applications_df,
    #         width="stretch",
    #         num_rows="dynamic",
    #     )
    # )

    st.subheader(
        "Ranked Programs"
    )

    st.info(
        "Edit the Rank column to reorder programs."
    )

    ranking_df = (
        build_rank_dataframe(
            preferences["ranking"]
        )
    )

    edited_rankings = st.data_editor(
        ranking_df,
        width="stretch",
        num_rows="dynamic",
    )

    st.subheader(
        "Modify Ranking"
    )

    available_programs = [

        p

        for p in get_program_names()

        if p not in preferences["ranking"]
    ]

    new_program = st.selectbox(
        "Program To Add",
        available_programs,
    )

    if st.button(
        "Add To Ranking"
    ):

        if (
            new_program
            not in preferences["ranking"]
        ):

            preferences["ranking"].append(
                new_program
            )

            st.success(
                f"Added {new_program}"
            )

    remove_program = st.selectbox(
        "Program To Remove",
        preferences["ranking"],
    )

    if st.button(
        "Remove From Ranking"
    ):

        preferences["ranking"] = [

            p

            for p in preferences["ranking"]

            if p != remove_program
        ]

        st.success(
            f"Removed {remove_program}"
        )

    if st.button(
            "Save Preferences"
        ):
    
            # preferences[
            #     "applications"
            # ] = edited_applications[
            #     "Program"
            # ].tolist()
    
            edited_rankings = (
                edited_rankings
                .sort_values(
                    "Rank"
                )
            )
    
            preferences["ranking"] = (
                edited_rankings[
                    "Program"
                ]
                .tolist()
            )
    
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
    
            st.success(
                "Preferences saved."
            )
    
            all_programs = (
                get_program_names()
            )
        
            program_to_add = (
                st.selectbox(
                    "Add Program",
                    all_programs,
                )
            )
        
            if st.button(
                "Add To Ranking"
            ):
        
                preferences[
                    "ranking"
                ].append(
                    program_to_add
                )
        
            new_program = st.selectbox(
                "Program To Add",
                get_program_names(),
            )