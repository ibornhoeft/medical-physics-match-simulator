"""
preferences_editor.py

Unified persistence and interactive ranking list editor.
Stores ranking list, cutoffs, interested/applied flags, interview outcomes,
and per-program research weight overrides in local applicant preferences.
"""

import json
from pathlib import Path

import streamlit as st

from src.data.applicant_loader import SAMPLE_PREFERENCES_PATH, resolve_preferences_path
from src.data.program_loader import load_programs

DEFAULT_LOCAL_PREFERENCES = Path("data/applicants/user_preferences.json")


def _active_preferences_file() -> Path:
    resolved = resolve_preferences_path()
    return resolved if resolved != SAMPLE_PREFERENCES_PATH else DEFAULT_LOCAL_PREFERENCES


def load_preferences() -> dict:
    source_path = resolve_preferences_path()
    if not source_path.exists():
        return {
            "name": "Applicant",
            "ranking": [],
            "tier1_cutoff": 15,
            "tier2_cutoff": 20,
            "interested_programs": [],
            "applied_programs": [],
            "interview_outcomes": {},
            "program_weight_overrides": {},
        }

    with open(source_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    data.setdefault("name", "Applicant")
    data.setdefault("ranking", [])
    data.setdefault("tier1_cutoff", 15)
    data.setdefault("tier2_cutoff", 20)
    data.setdefault("interested_programs", list(data.get("ranking", [])))
    data.setdefault("applied_programs", [])
    data.setdefault("interview_outcomes", {})
    data.setdefault("program_weight_overrides", {})
    return data


def save_preferences(preferences: dict) -> None:
    target = _active_preferences_file()
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(preferences, f, indent=4)


def initialize_session_state() -> None:
    preferences = load_preferences()
    if "ranking" not in st.session_state:
        st.session_state["ranking"] = list(preferences.get("ranking", []))
    if "tier1_cutoff" not in st.session_state:
        st.session_state["tier1_cutoff"] = int(preferences.get("tier1_cutoff", 15))
    if "tier2_cutoff" not in st.session_state:
        st.session_state["tier2_cutoff"] = int(preferences.get("tier2_cutoff", 20))


def persist_current_ranking() -> None:
    preferences = load_preferences()
    t1 = int(st.session_state["tier1_cutoff"])
    t2 = max(t1, int(st.session_state["tier2_cutoff"]))
    preferences["ranking"] = st.session_state["ranking"]
    preferences["tier1_cutoff"] = t1
    preferences["tier2_cutoff"] = t2
    save_preferences(preferences)


def get_tier_label(rank_idx: int, t1: int, t2: int) -> str:
    if rank_idx <= t1:
        return "Tier 1"
    if rank_idx <= t2:
        return "Tier 2"
    return "Safety"


def render_preferences_editor() -> None:
    st.subheader("Match Rank Order List (ROL)")

    initialize_session_state()

    ranking = st.session_state["ranking"]
    list_len = max(1, len(ranking))

    st.session_state["tier1_cutoff"] = min(st.session_state["tier1_cutoff"], list_len)
    st.session_state["tier2_cutoff"] = min(
        max(st.session_state["tier1_cutoff"], st.session_state["tier2_cutoff"]),
        list_len,
    )

    col_count, col_t1, col_t2 = st.columns(3)
    with col_count:
        st.metric("Ranked Match Programs", len(ranking))
    with col_t1:
        st.number_input(
            "Tier 1 Cutoff (Ranks 1 to N)",
            min_value=1,
            max_value=list_len,
            step=1,
            key="tier1_cutoff",
            on_change=persist_current_ranking,
        )
    with col_t2:
        st.number_input(
            "Tier 2 Cutoff (Ranks up to N)",
            min_value=st.session_state["tier1_cutoff"],
            max_value=list_len,
            step=1,
            key="tier2_cutoff",
            on_change=persist_current_ranking,
        )

    st.divider()

    match_2027_programs = load_programs(year=2027, match_only=True)
    
    prefs = load_preferences()
    active_names = set(prefs.get("interested_programs", [])) | set(prefs.get("applied_programs", []))
    show_all_match = st.checkbox("Show all 2027 Match programs (including Not Interested)", value=False)
    available_programs = sorted(
        p.name
        for p in match_2027_programs.values()
        if p.name not in ranking and (show_all_match or p.name in active_names)
    )

    st.markdown("### Add 2027 Match Program")
    add_col1, add_col2 = st.columns([4, 1])
    with add_col1:
        selected_program = st.selectbox(
            "Program To Add",
            options=available_programs,
            label_visibility="collapsed",
        )
    with add_col2:
        if st.button("Add to ROL", width="stretch"):
            if selected_program:
                ranking.append(selected_program)
                st.session_state["ranking"] = ranking
                persist_current_ranking()
                # Also mark as Interested automatically
                prefs = load_preferences()
                if selected_program not in prefs["interested_programs"]:
                    prefs["interested_programs"].append(selected_program)
                    save_preferences(prefs)
                st.rerun()

    st.divider()
    st.markdown("### Current Ranking Order")

    t1 = st.session_state["tier1_cutoff"]
    t2 = st.session_state["tier2_cutoff"]
    prefs = load_preferences()
    outcomes = prefs.get("interview_outcomes", {})

    for index, program in enumerate(ranking):
        tier_tag = get_tier_label(index + 1, t1, t2)
        outcome_status = outcomes.get(program, "Pending")
        badge = ""
        if outcome_status == "Invited":
            badge = " · 🟢 Invited"
        elif outcome_status in ("Rejected", "Ghosted"):
            badge = f" · 🔴 {outcome_status}"

        col1, col2, col3, col4, col5 = st.columns([1.5, 4.9, 0.7, 0.7, 1.0])
        with col1:
            st.write(f"**{index + 1}** · `{tier_tag}`")
        with col2:
            st.write(f"{program}{badge}")
        with col3:
            if st.button("↑", key=f"up_{index}", disabled=index == 0):
                ranking[index - 1], ranking[index] = ranking[index], ranking[index - 1]
                persist_current_ranking()
                st.rerun()
        with col4:
            if st.button("↓", key=f"down_{index}", disabled=index == len(ranking) - 1):
                ranking[index], ranking[index + 1] = ranking[index + 1], ranking[index]
                persist_current_ranking()
                st.rerun()
        with col5:
            if st.button("Remove", key=f"remove_{index}"):
                ranking.pop(index)
                persist_current_ranking()
                st.rerun()