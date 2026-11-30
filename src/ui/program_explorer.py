"""
program_explorer.py

Unified Program Explorer, Application Tracker, and ROL Builder.
"""

import pandas as pd
import streamlit as st

from src.models.config import SimulationConfig
from src.data.program_repository import load_programs_dataframe
from src.simulation.interview import get_base_program_research_weight
from src.data.program_loader import load_programs
from src.ui.preferences_editor import load_preferences, save_preferences

OUTCOME_OPTIONS = ["Pending", "Invited", "Rejected", "Ghosted"]


def render_program_explorer() -> None:
    st.subheader("Program Explorer & Application Tracker")
    st.caption(
        "Flag programs you are interested in (Match & Non-Match), mark where you have applied, "
        "log interview outcomes, tune per-program research weights, and add Match programs to your ROL."
    )

    df = load_programs_dataframe()
    prefs = load_preferences()
    cfg = SimulationConfig()
    cfg.program_weight_overrides = prefs.get("program_weight_overrides", {})

    # Load Program objects so we can compute exact default research weights
    all_progs = load_programs(year=2027, match_only=False)
    prog_obj_map = {p.name: p for p in all_progs.values()}

    interested_set = set(prefs.get("interested_programs", []))
    applied_set = set(prefs.get("applied_programs", []))
    ranking_list = list(prefs.get("ranking", []))
    ranking_set = set(ranking_list)
    outcomes_map = dict(prefs.get("interview_outcomes", {}))
    overrides_map = dict(prefs.get("program_weight_overrides", {}))

    # Top summary metrics
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.metric("Interested", len(interested_set))
    with m2:
        st.metric("Applied", len(applied_set))
    with m3:
        invited_count = sum(1 for v in outcomes_map.values() if v == "Invited")
        st.metric("Interview Invites", invited_count)
    with m4:
        st.metric("In Match ROL", len(ranking_list))

    # Filters
    fcol1, fcol2, fcol3, fcol4 = st.columns([2, 1.5, 1.5, 2])
    with fcol1:
        track_options = sorted(df["track"].dropna().unique().tolist())
        selected_tracks = st.multiselect(
            "Track",
            track_options,
            default=track_options,
        )
    with fcol2:
        match_filter = st.selectbox(
            "Program Type",
            options=["All Programs", "Match Only (2027)", "Non-Match Only (2027)"],
            index=0,
        )
    with fcol3:
        status_filter = st.selectbox(
            "My Pipeline Filter",
            options=[
                "All Programs",
                "Interested",
                "Applied",
                "Has Outcome (Invited/Rejected)",
                "In Match ROL",
            ],
            index=0,
        )
    with fcol4:
        search_text = st.text_input("Search Program Name", value="")

    filtered = df[df["track"].isin(selected_tracks)].copy()

    if "match_code_2027" in filtered.columns:
        if match_filter == "Match Only (2027)":
            filtered = filtered[filtered["match_code_2027"].notna()]
        elif match_filter == "Non-Match Only (2027)":
            filtered = filtered[filtered["match_code_2027"].isna()]

    if search_text.strip():
        filtered = filtered[
            filtered["program_name"].str.contains(search_text.strip(), case=False, na=False)
        ]

    if status_filter == "Interested":
        filtered = filtered[filtered["program_name"].isin(interested_set)]
    elif status_filter == "Applied":
        filtered = filtered[filtered["program_name"].isin(applied_set)]
    elif status_filter == "Has Outcome (Invited/Rejected)":
        decided = {k for k, v in outcomes_map.items() if v in ("Invited", "Rejected", "Ghosted")}
        filtered = filtered[filtered["program_name"].isin(decided)]
    elif status_filter == "In Match ROL":
        filtered = filtered[filtered["program_name"].isin(ranking_set)]

    # Build interactive editor dataframe
    rows = []
    for _, row in filtered.iterrows():
        name = row["program_name"]
        is_match = pd.notna(row.get("match_code_2027"))
        p_obj = prog_obj_map.get(name)
        default_w = (
            get_base_program_research_weight(p_obj, cfg)
            if p_obj is not None
            else 0.60
        )
        effective_w = float(overrides_map.get(name, default_w))

        rows.append(
            {
                "Program": name,
                "Type": "Match" if is_match else "Non-Match",
                "Track": row.get("track", "-"),
                "2027 Pos": int(row["positions_2027"]) if pd.notna(row.get("positions_2027")) else 0,
                "PhD Only": "Yes" if row.get("phd_2027") else "No",
                "Desirability": round(float(row["historical_desirability"]), 2)
                if pd.notna(row.get("historical_desirability"))
                else None,
                "Research Wt": round(effective_w, 2),
                "Interested": name in interested_set,
                "Applied": name in applied_set,
                "Outcome": outcomes_map.get(name, "Pending"),
                "In ROL": name in ranking_set,
            }
        )

    editor_df = pd.DataFrame(rows)

    if editor_df.empty:
        st.info("No programs match your current filters.")
        return

    edited_df = st.data_editor(
        editor_df,
        column_config={
            "Program": st.column_config.TextColumn("Program", disabled=True),
            "Type": st.column_config.TextColumn("Type", disabled=True),
            "Track": st.column_config.TextColumn("Track", disabled=True),
            "2027 Pos": st.column_config.NumberColumn("2027 Pos", disabled=True),
            "PhD Only": st.column_config.TextColumn("PhD Only", disabled=True),
            "Desirability": st.column_config.NumberColumn("Desirability", format="%.2f", disabled=True),
            "Research Wt": st.column_config.NumberColumn(
                "Research Wt",
                min_value=0.0,
                max_value=1.0,
                step=0.05,
                format="%.2f",
                help="0.0 = purely clinical, 1.0 = purely research.",
            ),
            "Interested": st.column_config.CheckboxColumn("Interested"),
            "Applied": st.column_config.CheckboxColumn("Applied"),
            "Outcome": st.column_config.SelectboxColumn(
                "Outcome",
                options=OUTCOME_OPTIONS,
                required=True,
            ),
            "In ROL": st.column_config.CheckboxColumn(
                "In ROL",
                help="Check to add Match programs to your Rank Order List.",
            ),
        },
        hide_index=True,
        width="stretch",
        height=600,
        key="program_tracker_editor",
    )

    if st.button("Save Program Updates", type="primary"):
        non_match_skipped = []

        for _, r in edited_df.iterrows():
            name = r["Program"]
            is_match = r["Type"] == "Match"

            # Interested
            if r["Interested"]:
                interested_set.add(name)
            else:
                interested_set.discard(name)

            # Applied (auto-mark Interested if Applied)
            if r["Applied"]:
                applied_set.add(name)
                interested_set.add(name)
            else:
                applied_set.discard(name)

            # Outcome (auto-mark Applied if an outcome is recorded)
            outcome = r["Outcome"]
            if outcome != "Pending":
                outcomes_map[name] = outcome
                applied_set.add(name)
                interested_set.add(name)
            else:
                outcomes_map.pop(name, None)

            # Research Weight Override
            p_obj = prog_obj_map.get(name)
            cfg_no_override = SimulationConfig()
            base_default = (
                get_base_program_research_weight(p_obj, cfg_no_override)
                if p_obj is not None
                else 0.60
            )
            new_w = round(float(r["Research Wt"]), 2)
            if abs(new_w - round(base_default, 2)) > 1e-6:
                overrides_map[name] = new_w
            else:
                overrides_map.pop(name, None)

            # Match ROL Sync
            if r["In ROL"]:
                if is_match:
                    if name not in ranking_list:
                        ranking_list.append(name)
                else:
                    non_match_skipped.append(name)
            else:
                if name in ranking_list:
                    ranking_list.remove(name)

        prefs["interested_programs"] = sorted(interested_set)
        prefs["applied_programs"] = sorted(applied_set)
        prefs["interview_outcomes"] = outcomes_map
        prefs["program_weight_overrides"] = overrides_map
        prefs["ranking"] = ranking_list
        save_preferences(prefs)

        st.session_state["ranking"] = ranking_list

        if non_match_skipped:
            st.warning(
                f"Saved updates! Skipped adding non-match program(s) to Match ROL: {', '.join(non_match_skipped)}"
            )
        else:
            st.success("Saved all program statuses, outcomes, research weights, and ROL updates!")
        st.rerun()