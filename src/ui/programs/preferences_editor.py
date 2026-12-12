"""
preferences_editor.py

Unified persistence and fragment-isolated side-by-side ROL editor keyed by program_id.
"""

import json
import streamlit as st

from src.data.applicant_loader import normalize_preferences_dict, resolve_preferences_path
from src.models.config import SimulationConfig
from src.ui.programs.rol_list_widget import get_tier_label, inject_compact_rol_css, render_rol_column
from src.ui.programs.rol_whatif_view import render_whatif_side_column, render_whatif_top_bar

__all__ = ["get_tier_label", "load_preferences", "render_preferences_editor", "save_preferences"]

def load_preferences() -> dict:
    source_path = resolve_preferences_path()
    with open(source_path, "r", encoding="utf-8") as f:
        return normalize_preferences_dict(json.load(f))

def save_preferences(preferences: dict) -> None:
    norm = normalize_preferences_dict(preferences)
    serializable = {
        "name": norm["name"], "ranking": [int(x) for x in norm["ranking"]],
        "tier1_cutoff": int(norm["tier1_cutoff"]), "tier2_cutoff": int(norm["tier2_cutoff"]),
        "interested_programs": [int(x) for x in norm["interested_programs"]],
        "applied_programs": [int(x) for x in norm["applied_programs"]],
        "program_statuses": {str(k): v for k, v in norm["program_statuses"].items()},
        "interview_outcomes": {str(k): v for k, v in norm["interview_outcomes"].items()},
        "program_weight_overrides": {str(k): float(v) for k, v in norm["program_weight_overrides"].items()},
        "whatif_ranking": [int(x) for x in norm["whatif_ranking"]],
        "whatif_t1": int(norm["whatif_t1"]), "whatif_t2": int(norm["whatif_t2"]),
        "app_settings": dict(norm["app_settings"]),
    }
    target = resolve_preferences_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, "w", encoding="utf-8") as f:
        json.dump(serializable, f, indent=4)

@st.fragment
def _render_rol_fragment(current_cfg: SimulationConfig | None) -> None:
    inject_compact_rol_css()
    h_left, h_right = st.columns([2.5, 1.5])
    h_left.subheader("Match Rank Order List (ROL)")
    compare_mode = h_right.toggle("Side-by-Side What-If Comparison", value=False, key="rol_compare_toggle")

    prefs = load_preferences()
    ranking: list[int] = [int(x) for x in prefs.get("ranking", [])]
    list_len = max(1, len(ranking))
    t1 = min(int(prefs.get("tier1_cutoff", 15)), list_len)
    t2 = min(max(t1, int(prefs.get("tier2_cutoff", 20))), list_len)

    if compare_mode:
        render_whatif_top_bar(prefs, current_cfg)

    active_ids = set(prefs.get("interested_programs", [])) | set(prefs.get("applied_programs", []))
    show_all = st.checkbox("Show all 2027 Match programs in Add dropdown (including Not Interested)", value=False)
    allowed_ids = None if show_all else active_ids

    def _save_main_ranking(new_list: list[int]) -> None:
        prefs["ranking"] = new_list
        prefs["interested_programs"] = list(dict.fromkeys(list(prefs["interested_programs"]) + new_list))
        save_preferences(prefs)
        st.rerun(scope="fragment")

    left_col, right_col = st.columns(2) if compare_mode else (st.container(), None)
    with left_col:
        if compare_mode:
            st.markdown("#### Baseline ROL (Saved)")
        c1, c2, c3 = st.columns(3)
        c1.metric("Ranked Programs", len(ranking))
        new_t1 = int(c2.number_input("Tier 1 Cutoff", 1, list_len, t1, step=1, key="main_t1_in"))
        new_t2 = int(c3.number_input("Tier 2 Cutoff", new_t1, list_len, max(new_t1, t2), step=1, key="main_t2_in"))
        if new_t1 != t1 or new_t2 != t2:
            prefs["tier1_cutoff"], prefs["tier2_cutoff"] = new_t1, new_t2
            save_preferences(prefs)
            st.rerun(scope="fragment")
        render_rol_column(
            key_prefix="main_rol", ranking=ranking, t1=new_t1, t2=new_t2,
            outcomes=prefs.get("interview_outcomes", {}), allowed_ids=allowed_ids, on_update=_save_main_ranking,
        )

    if compare_mode and right_col is not None:
        with right_col:
            render_whatif_side_column(prefs, allowed_ids, save_preferences)

def render_preferences_editor(current_cfg: SimulationConfig | None = None) -> None:
    _render_rol_fragment(current_cfg)