"""
table_editor.py

Interactive program table editor keyed internally by canonical program_id.
"""

import pandas as pd
import streamlit as st

from src.data.program_loader import load_programs
from src.data.program_repository import get_name_to_id_map, get_program_name
from src.models.config import SimulationConfig
from src.simulation.interview import get_base_program_research_weight
from src.ui.dev_mode import is_dev_mode
from src.ui.programs.preferences_editor import save_preferences

PIPELINE_STATUSES = [
    "Not Interested", "Interested", "Applied", "Invited", "Interviewed",
    "Ranked", "Interviewed and then Rejected", "Rejected Outright", "Ghosted", "Withdrawn",
]
ACTIVE_INTEREST_STATUSES = set(PIPELINE_STATUSES) - {"Not Interested"}
APPLIED_OR_BEYOND_STATUSES = ACTIVE_INTEREST_STATUSES - {"Interested"}


def resolve_program_status(program_id: int, prefs: dict) -> str:
    explicit = prefs.get("program_statuses", {}).get(program_id)
    if explicit in PIPELINE_STATUSES:
        return explicit
    outcomes = prefs.get("interview_outcomes", {})
    if program_id in outcomes:
        legacy = outcomes[program_id]
        return "Rejected Outright" if legacy == "Rejected" else legacy
    if program_id in set(prefs.get("ranking", [])):
        return "Ranked"
    if program_id in set(prefs.get("applied_programs", [])):
        return "Applied"
    if program_id in set(prefs.get("interested_programs", [])):
        return "Interested"
    return "Not Interested"


def render_program_table_editor(filtered_df: pd.DataFrame, prefs: dict) -> None:
    cfg = SimulationConfig()
    cfg.program_weight_overrides = prefs.get("program_weight_overrides", {})
    prog_obj_map = {p.program_id: p for p in load_programs(year=2027, match_only=False).values()}

    ranking_list: list[int] = [int(x) for x in prefs.get("ranking", [])]
    overrides_map = dict(prefs.get("program_weight_overrides", {}))
    dev = is_dev_mode()

    rows = []
    for _, row in filtered_df.iterrows():
        pid = int(row["program_id"])
        is_match = pd.notna(row.get("match_code_2027"))
        p_obj = prog_obj_map.get(pid)
        default_w = get_base_program_research_weight(p_obj, cfg) if p_obj else 0.60
        row_data = {
            "ID": pid,
            "Program": row["program_name"],
            "City": row.get("city") or "-",
            "State": row.get("state") or "-",
            "Type": "Match" if is_match else "Non-Match",
            "Track": row.get("track", "-"),
            "2027 Pos": int(row["positions_2027"]) if pd.notna(row.get("positions_2027")) else 0,
            "PhD Only": "Yes" if row.get("phd_2027") else "No",
            "Status": resolve_program_status(pid, prefs),
        }
        if dev:
            row_data["Desirability"] = (
                round(float(row["historical_desirability"]), 2)
                if pd.notna(row.get("historical_desirability"))
                else None
            )
            row_data["Research Wt"] = round(float(overrides_map.get(pid, default_w)), 2)
        rows.append(row_data)

    edited_df = st.data_editor(
        pd.DataFrame(rows),
        column_config={
            "ID": None,
            "Program": st.column_config.TextColumn("Program", disabled=True),
            "City": st.column_config.TextColumn("City", disabled=True),
            "State": st.column_config.TextColumn("State", disabled=True),
            "Type": st.column_config.TextColumn("Type", disabled=True),
            "Track": st.column_config.TextColumn("Track", disabled=True),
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
        name_to_id = get_name_to_id_map()
        non_match_skipped = []

        for _, r in edited_df.iterrows():
            pid = int(r["ID"]) if "ID" in r and pd.notna(r["ID"]) else name_to_id[r["Program"]]
            is_match, status = r["Type"] == "Match", r["Status"]

            if status == "Not Interested":
                statuses_map.pop(pid, None)
                interested_set.discard(pid)
                applied_set.discard(pid)
                outcomes_map.pop(pid, None)
            else:
                statuses_map[pid] = status
                if status in ACTIVE_INTEREST_STATUSES:
                    interested_set.add(pid)
                if status in APPLIED_OR_BEYOND_STATUSES:
                    applied_set.add(pid)
                if status in ("Invited", "Interviewed", "Ranked", "Interviewed and then Rejected", "Rejected Outright", "Ghosted", "Withdrawn"):
                    outcomes_map[pid] = status
                else:
                    outcomes_map.pop(pid, None)

            if dev and "Research Wt" in r:
                p_obj = prog_obj_map.get(pid)
                base_w = get_base_program_research_weight(p_obj, SimulationConfig()) if p_obj else 0.60
                new_w = round(float(r["Research Wt"]), 2)
                if abs(new_w - round(base_w, 2)) > 1e-6:
                    overrides_map[pid] = new_w
                else:
                    overrides_map.pop(pid, None)

            if status == "Ranked":
                if is_match and pid not in ranking_list:
                    ranking_list.append(pid)
                elif not is_match:
                    non_match_skipped.append(get_program_name(pid))
            elif pid in ranking_list:
                ranking_list.remove(pid)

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
            st.success("Saved all program statuses and ROL updates!")
        st.rerun()