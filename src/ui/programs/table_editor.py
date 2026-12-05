"""
program_table_editor.py

Interactive program table editor with unified pipeline status dropdown,
research weight overrides, and Rank Order List (ROL) synchronization.
"""

import pandas as pd
import streamlit as st

from src.data.program_loader import load_programs
from src.models.config import SimulationConfig
from src.simulation.interview import get_base_program_research_weight
from src.ui.programs.preferences_editor import save_preferences
from src.ui.dev_mode import is_dev_mode

PIPELINE_STATUSES = [
    "Not Interested",
    "Interested",
    "Applied",
    "Invited",
    "Interviewed",
    "Ranked",
    "Interviewed and then Rejected",
    "Rejected Outright",
    "Ghosted",
    "Withdrawn",
]

ACTIVE_INTEREST_STATUSES = {
    "Interested",
    "Applied",
    "Invited",
    "Interviewed",
    "Ranked",
    "Interviewed and then Rejected",
    "Rejected Outright",
    "Ghosted",
    "Withdrawn",
}

APPLIED_OR_BEYOND_STATUSES = {
    "Applied",
    "Invited",
    "Interviewed",
    "Ranked",
    "Interviewed and then Rejected",
    "Rejected Outright",
    "Ghosted",
    "Withdrawn",
}


def resolve_program_status(name: str, prefs: dict) -> str:
    """Backward-compatible lookup of unified pipeline status for a program."""
    explicit = prefs.get("program_statuses", {}).get(name)
    if explicit in PIPELINE_STATUSES:
        return explicit
    outcomes = prefs.get("interview_outcomes", {})
    if name in outcomes:
        legacy = outcomes[name]
        return "Rejected Outright" if legacy == "Rejected" else legacy
    if name in set(prefs.get("ranking", [])):
        return "Ranked"
    if name in set(prefs.get("applied_programs", [])):
        return "Applied"
    if name in set(prefs.get("interested_programs", [])):
        return "Interested"
    return "Not Interested"


def render_program_table_editor(filtered_df: pd.DataFrame, prefs: dict) -> None:
    cfg = SimulationConfig()
    cfg.program_weight_overrides = prefs.get("program_weight_overrides", {})
    prog_obj_map = {p.name: p for p in load_programs(year=2027, match_only=False).values()}

    ranking_list = list(prefs.get("ranking", []))
    ranking_set = set(ranking_list)
    overrides_map = dict(prefs.get("program_weight_overrides", {}))

    dev = is_dev_mode()
    rows = []
    for _, row in filtered_df.iterrows():
        name = row["program_name"]
        is_match = pd.notna(row.get("match_code_2027"))
        p_obj = prog_obj_map.get(name)
        default_w = get_base_program_research_weight(p_obj, cfg) if p_obj else 0.60
        row_data = {
            "Program": name,
            "City": row.get("city") or "-",
            "State": row.get("state") or "-",
            "Type": "Match" if is_match else "Non-Match",
            "Track": row.get("track", "-"),
            "2027 Pos": int(row["positions_2027"]) if pd.notna(row.get("positions_2027")) else 0,
            "PhD Only": "Yes" if row.get("phd_2027") else "No",
            "Status": resolve_program_status(name, prefs),
        }
        if dev:
            row_data["Desirability"] = (
                round(float(row["historical_desirability"]), 2)
                if pd.notna(row.get("historical_desirability"))
                else None
            )
            row_data["Research Wt"] = round(float(overrides_map.get(name, default_w)), 2)
        rows.append(row_data)

    edited_df = st.data_editor(
        pd.DataFrame(rows),
        column_config={
            "Program": st.column_config.TextColumn("Program", disabled=True),
            "Type": st.column_config.TextColumn("Type", disabled=True),
            "Track": st.column_config.TextColumn("Track", disabled=True),
            "City": st.column_config.TextColumn("City", disabled=True),
            "State/Province": st.column_config.TextColumn("State", disabled=True),
            "2027 Pos": st.column_config.NumberColumn("2027 Pos", disabled=True),
            "PhD Only": st.column_config.TextColumn("PhD Only", disabled=True),
            "Desirability": st.column_config.NumberColumn("Desirability", format="%.2f", disabled=True),
            "Research Wt": st.column_config.NumberColumn("Research Wt", min_value=0.0, max_value=1.0, step=0.05, format="%.2f"),
            "Status": st.column_config.SelectboxColumn("Status", options=PIPELINE_STATUSES, required=True),
        },
        hide_index=True,
        width="stretch",
        height=560,
        key="program_tracker_editor",
    )

    if st.button("Save Program Updates", type="primary"):
        statuses_map = dict(prefs.get("program_statuses", {}))
        interested_set = set(prefs.get("interested_programs", []))
        applied_set = set(prefs.get("applied_programs", []))
        outcomes_map = dict(prefs.get("interview_outcomes", {}))
        non_match_skipped = []

        for _, r in edited_df.iterrows():
            name, is_match, status = r["Program"], r["Type"] == "Match", r["Status"]
            if r["In ROL"] and is_match and status in ("Not Interested", "Interested", "Applied", "Invited", "Interviewed"):
                status = "Ranked"

            if status == "Not Interested":
                statuses_map.pop(name, None)
                interested_set.discard(name)
                applied_set.discard(name)
                outcomes_map.pop(name, None)
            else:
                statuses_map[name] = status
                if status in ACTIVE_INTEREST_STATUSES:
                    interested_set.add(name)
                if status in APPLIED_OR_BEYOND_STATUSES:
                    applied_set.add(name)
                if status in ("Invited", "Interviewed", "Ranked", "Interviewed and then Rejected", "Rejected Outright", "Ghosted", "Withdrawn"):
                    outcomes_map[name] = status
                else:
                    outcomes_map.pop(name, None)

            if dev and "Research Wt" in r:
                p_obj = prog_obj_map.get(name)
                base_w = get_base_program_research_weight(p_obj, SimulationConfig()) if p_obj else 0.60
                new_w = round(float(r["Research Wt"]), 2)
                if abs(new_w - round(base_w, 2)) > 1e-6:
                    overrides_map[name] = new_w
                else:
                    overrides_map.pop(name, None)

            if status == "Ranked":
                if is_match and name not in ranking_list:
                    ranking_list.append(name)
                elif not is_match:
                    non_match_skipped.append(name)
            elif name in ranking_list:
                ranking_list.remove(name)

        prefs["program_statuses"] = statuses_map
        prefs["interested_programs"] = sorted(interested_set)
        prefs["applied_programs"] = sorted(applied_set)
        prefs["interview_outcomes"] = outcomes_map
        prefs["program_weight_overrides"] = overrides_map
        prefs["ranking"] = ranking_list
        save_preferences(prefs)
        st.session_state["ranking"] = ranking_list

        if non_match_skipped:
            st.warning(f"Saved updates! Skipped non-match program(s) for ROL: {', '.join(non_match_skipped)}")
        else:
            st.success("Saved all program statuses, research weights, and ROL updates!")
        st.rerun()