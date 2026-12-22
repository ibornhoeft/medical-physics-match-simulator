"""
strength_estimator.py

Fragment-isolated Bayesian strength & program weight estimator synced with Program Explorer.
"""

import pandas as pd
import streamlit as st

from src.analysis.bayesian_strength import (
    estimate_expected_applicants, infer_program_research_weights, run_bayesian_strength_grid,
)
from src.data.program_loader import load_programs
from src.data.program_repository import get_program_name
from src.models.config import SimulationConfig
from src.simulation.interview import get_base_program_research_weight
from src.ui.dev_mode import is_dev_mode
from src.ui.programs.outcome_sync import (
    APPLIED_PLUS_STATUSES, ESTIMATOR_OUTCOMES, merge_estimator_outcome, to_estimator_outcome,
)
from src.ui.programs.preferences_editor import load_preferences, save_preferences

def _sync_applied_outcomes(prefs: dict) -> dict[int, str]:
    outcomes: dict[int, str] = {int(k): v for k, v in prefs.get("interview_outcomes", {}).items()}
    statuses: dict[int, str] = {int(k): v for k, v in prefs.get("program_statuses", {}).items()}
    applied_ids = {int(pid) for pid in prefs.get("applied_programs", [])} | {int(pid) for pid in prefs.get("ranking", [])}
    for pid, st_val in statuses.items():
        if st_val in APPLIED_PLUS_STATUSES:
            applied_ids.add(pid)
    changed = False
    for pid in applied_ids:
        if pid not in outcomes:
            outcomes[pid] = "Pending"
            changed = True
    if changed:
        prefs["interview_outcomes"] = outcomes
        save_preferences(prefs)
    return outcomes

@st.fragment
def _render_estimator_fragment() -> None:
    st.subheader("Applicant Strength Estimator (Calibrated Bayesian Model)")
    prefs = load_preferences()
    cfg = SimulationConfig()
    cfg.program_weight_overrides = prefs.get("program_weight_overrides", {})
    all_progs = load_programs(year=2027, match_only=False)
    pid_to_prog = {p.program_id: p for p in all_progs.values()}
    name_to_prog = {p.name: p for p in all_progs.values()}
    outcomes_map = _sync_applied_outcomes(prefs)

    use_flat = st.checkbox("Use uninformative flat prior (rely strictly on interview outcomes)", value=True, key="est_flat")
    p1, p2, p3, p4 = st.columns(4)
    r_mean = p1.slider("Research Prior Mean", 0.10, 0.95, 0.70, 0.05, disabled=use_flat, key="est_rm")
    r_std = p2.slider("Research Prior ±", 0.05, 0.40, 0.15, 0.05, disabled=use_flat, key="est_rs")
    c_mean = p3.slider("Clinical Prior Mean", 0.05, 0.95, 0.20, 0.05, disabled=use_flat, key="est_cm")
    c_std = p4.slider("Clinical Prior ±", 0.05, 0.40, 0.15, 0.05, disabled=use_flat, key="est_cs")

    show_all = st.checkbox("Show all programs in Add dropdown (including Not Interested)", value=False, key="est_show_all")
    statuses = {int(k): v for k, v in prefs.get("program_statuses", {}).items()}
    not_interested = {pid for pid, s in statuses.items() if s == "Not Interested"}
    avail_pids = sorted(
        [pid for pid in pid_to_prog if pid not in outcomes_map and (show_all or pid not in not_interested)],
        key=get_program_name,
    )

    q1, q2, q3 = st.columns([3.5, 1.5, 1.0])
    quick_pid = q1.selectbox("Add Program", options=avail_pids, format_func=get_program_name, key="est_quick_prog")
    quick_status = q2.selectbox("Initial Status", options=["Pending", "Invited", "Rejected", "Ghosted"], key="est_quick_status")
    q3.write("")
    if q3.button("+ Add", width="stretch", key="est_add_btn") and quick_pid is not None:
        pid_int = int(quick_pid)
        outcomes_map[pid_int] = quick_status
        if pid_int not in prefs["applied_programs"]:
            prefs["applied_programs"].append(pid_int)
        prefs["interview_outcomes"] = outcomes_map
        save_preferences(prefs)
        st.rerun(scope="fragment")

    dev = is_dev_mode()
    rows = []
    for pid in sorted(outcomes_map.keys(), key=get_program_name):
        st_val = to_estimator_outcome(outcomes_map[pid])
        p_obj = pid_to_prog.get(pid)
        name = get_program_name(pid)
        is_match = getattr(p_obj, "match_program", True) if p_obj else True
        ipp = 3.2 if "ut southwestern" in name.lower() else (3.5 if not is_match else cfg.interviews_per_position)
        row = {
            "_pid": pid,
            "Include": st_val in ("Invited", "Rejected", "Ghosted"),
            "Program": name,
            "Type": "Match" if is_match else "Non-Match",
            "Outcome": st_val,
            "Positions": p_obj.positions if p_obj else 1,
            "Est. Apps": round(estimate_expected_applicants(p_obj, cfg)),
            "Interviews / Slot": round(ipp, 1),
        }
        if dev:
            row["Research Wt"] = round(get_base_program_research_weight(p_obj, cfg) if p_obj else 0.60, 2)
        rows.append(row)

    if not rows:
        st.info("No applied programs or interview outcomes logged yet.")
        return

    edited = st.data_editor(
        pd.DataFrame(rows), hide_index=True, width="stretch",
        column_order=[c for c in rows[0].keys() if c != "_pid"],
        disabled=["Program", "Type", "Positions", "Est. Apps", "Interviews / Slot"] + (["Research Wt"] if dev else []),
        column_config={"Outcome": st.column_config.SelectboxColumn("Outcome", options=ESTIMATOR_OUTCOMES, required=True)},
        key="estimator_outcomes_editor",
    )

    new_outcomes = {
        int(r["_pid"]): merge_estimator_outcome(outcomes_map.get(int(r["_pid"])), str(r["Outcome"]))
        for _, r in edited.iterrows()
    }
    if new_outcomes != outcomes_map:
        prefs["interview_outcomes"] = new_outcomes
        save_preferences(prefs)
        st.rerun(scope="fragment")

    active_df = edited[edited["Include"] & (edited["Outcome"] != "Pending")].copy()
    if active_df.empty:
        st.info("Set at least one program to **Invited**, **Rejected**, or **Ghosted** (with **Include** checked) to compute posterior strength.")
        return

    res = run_bayesian_strength_grid(active_df, name_to_prog, cfg, use_flat, r_mean, r_std, c_mean, c_std)
    st.divider()
    k1, k2, k3 = st.columns(3)
    k1.metric("Posterior Research Strength", f"{res['r_mean']:.2f}", f"80% Range: {res['r_low']:.2f} – {res['r_high']:.2f}", delta_color="off")
    k2.metric("Posterior Clinical Strength", f"{res['c_mean']:.2f}", f"80% Range: {res['c_low']:.2f} – {res['c_high']:.2f}", delta_color="off")
    k3.write("")
    if k3.button("Apply Posterior Means to Simulator", type="primary", width="stretch", key="est_apply_btn"):
        st.session_state["sidebar_research_strength"], st.session_state["sidebar_clinical_strength"] = round(res["r_mean"], 2), round(res["c_mean"], 2)
        st.rerun()

    c1, c2 = st.columns(2)
    c1.area_chart(pd.DataFrame({"Research Strength": res["r_vals"], "Probability": res["r_marg"]}).set_index("Research Strength"))
    c2.area_chart(pd.DataFrame({"Clinical Strength": res["c_vals"], "Probability": res["c_marg"]}).set_index("Clinical Strength"))

    with st.expander("Reverse-Engineered Program Research Weights (Posterior Inference)", expanded=False):
        st.caption("Infers how strongly each observed program weighs Research vs. Clinical strength given your posterior profile and archetype prior.")
        w_df = infer_program_research_weights(active_df, name_to_prog, cfg, res)
        st.dataframe(w_df.drop(columns=["_pid"]), width="stretch", hide_index=True)
        b1, b2 = st.columns(2)
        if b1.button("Apply Inferred Weights to Simulation Overrides", key="apply_inferred_w_btn", width="stretch"):
            overrides = dict(prefs.get("program_weight_overrides", {}))
            for _, r in w_df.iterrows():
                overrides[int(r["_pid"])] = float(r["Inferred Wt"])
            prefs["program_weight_overrides"] = overrides
            save_preferences(prefs)
            st.success("Saved inferred program research weights to overrides!")
        if b2.button("Reset Weight Overrides", key="reset_inferred_w_btn", width="stretch"):
            prefs["program_weight_overrides"] = {}
            save_preferences(prefs)
            st.rerun(scope="fragment")

def render_strength_estimator() -> None:
    _render_estimator_fragment()