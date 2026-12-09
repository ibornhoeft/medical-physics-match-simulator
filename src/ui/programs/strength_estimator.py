"""
strength_estimator.py

Streamlit UI tab for Bayesian estimation of Applicant Research Strength
and Clinical Strength from observed interview outcomes (keyed by program_id).
"""

import pandas as pd
import streamlit as st

from src.analysis.bayesian_strength import (
    estimate_expected_applicants,
    run_bayesian_strength_grid,
)
from src.data.program_loader import load_programs
from src.data.program_repository import get_program_name
from src.models.config import SimulationConfig
from src.simulation.interview import get_base_program_research_weight
from src.ui.dev_mode import is_dev_mode
from src.ui.programs.preferences_editor import load_preferences, save_preferences


def render_strength_estimator() -> None:
    st.subheader("Applicant Strength Estimator (Calibrated Bayesian Model)")
    st.caption(
        "Combines your subjective CV baseline with observed interview invites and declines. "
        "Program-specific interview ratios stay isolated here and never overwrite your Match simulator settings."
    )

    prefs = load_preferences()
    cfg = SimulationConfig()
    cfg.program_weight_overrides = prefs.get("program_weight_overrides", {})

    all_progs = load_programs(year=2027, match_only=False)
    pid_to_prog = {p.program_id: p for p in all_progs.values()}
    name_to_prog = {p.name: p for p in all_progs.values()}
    outcomes_map: dict[int, str] = {int(k): v for k, v in prefs.get("interview_outcomes", {}).items()}

    st.markdown("### 1. Subjective CV Baseline (Prior)")
    use_flat_prior = st.checkbox(
        "Use uninformative flat prior (ignore CV baseline and rely strictly on interview outcomes)",
        value=False,
    )

    pcol1, pcol2, pcol3, pcol4 = st.columns(4)
    r_prior_mean = pcol1.slider("Research Prior Mean", 0.10, 0.95, 0.70, 0.05, disabled=use_flat_prior)
    r_prior_std = pcol2.slider("Research Prior Uncertainty (±)", 0.05, 0.40, 0.15, 0.05, disabled=use_flat_prior)
    c_prior_mean = pcol3.slider("Clinical Prior Mean", 0.05, 0.95, 0.20, 0.05, disabled=use_flat_prior)
    c_prior_std = pcol4.slider("Clinical Prior Uncertainty (±)", 0.05, 0.40, 0.15, 0.05, disabled=use_flat_prior)

    st.divider()
    st.markdown("### 2. Observed Interview Outcomes")

    qcol1, qcol2, qcol3 = st.columns([3.5, 1.5, 1.0])
    sorted_pids = sorted(pid_to_prog.keys(), key=get_program_name)
    quick_pid = qcol1.selectbox(
        "Select Program",
        options=sorted_pids,
        format_func=get_program_name,
        key="est_quick_prog",
    )
    quick_status = qcol2.selectbox(
        "Outcome",
        options=["Invited", "Rejected", "Ghosted", "Pending"],
        key="est_quick_status",
    )
    with qcol3:
        st.write("")
        st.write("")
        if st.button("Add / Update", width="stretch") and quick_pid is not None:
            pid_int = int(quick_pid)
            if quick_status == "Pending":
                outcomes_map.pop(pid_int, None)
            else:
                outcomes_map[pid_int] = quick_status
                if pid_int not in prefs["applied_programs"]:
                    prefs["applied_programs"].append(pid_int)
            prefs["interview_outcomes"] = outcomes_map
            save_preferences(prefs)
            st.rerun()

    dev = is_dev_mode()
    outcome_rows = []
    for pid in sorted(outcomes_map.keys(), key=get_program_name):
        status = outcomes_map[pid]
        if status not in ("Invited", "Rejected", "Ghosted"):
            continue
        p_obj = pid_to_prog.get(pid)
        name = get_program_name(pid)
        w_prog = get_base_program_research_weight(p_obj, cfg) if p_obj is not None else 0.60
        is_match = getattr(p_obj, "match_program", True) if p_obj is not None else True

        if "ut southwestern" in name.lower():
            default_ipp = 3.2
        elif not is_match:
            default_ipp = 3.5
        else:
            default_ipp = cfg.interviews_per_position

        row_dict = {
            "Include": True,
            "Program": name,
            "Type": "Match" if is_match else "Non-Match",
            "Outcome": status,
            "Positions": p_obj.positions if p_obj else 1,
            "Est. Apps": round(estimate_expected_applicants(p_obj, cfg)),
            "Interviews / Slot": round(default_ipp, 1),
        }
        if dev:
            row_dict["Research Wt"] = round(w_prog, 2)
        outcome_rows.append(row_dict)

    if not outcome_rows:
        st.info(
            "No interview invites or rejections logged yet. Add outcomes above or in the "
            "**Program Explorer & Tracker** tab."
        )
        return

    edited_outcomes = st.data_editor(
        pd.DataFrame(outcome_rows),
        column_config={
            "Include": st.column_config.CheckboxColumn("Include"),
            "Program": st.column_config.TextColumn("Program", disabled=True),
            "Type": st.column_config.TextColumn("Type", disabled=True),
            "Outcome": st.column_config.SelectboxColumn("Outcome", options=["Invited", "Rejected", "Ghosted"], required=True),
            "Research Wt": st.column_config.NumberColumn("Research Wt", min_value=0.0, max_value=1.0, step=0.05, format="%.2f"),
            "Positions": st.column_config.NumberColumn("Positions", disabled=True),
            "Est. Apps": st.column_config.NumberColumn("Est. Apps", disabled=True),
            "Interviews / Slot": st.column_config.NumberColumn(
                "Interviews / Slot", min_value=1.0, max_value=30.0, step=0.2, format="%.1f",
                help="Local to this estimator only (e.g., UT Southwestern = 16/5 = 3.2).",
            ),
        },
        hide_index=True,
        width="stretch",
        key="estimator_outcomes_editor",
    )

    active_df = edited_outcomes[edited_outcomes["Include"]].copy()
    if active_df.empty:
        st.warning("Check at least one outcome row to run the strength estimation.")
        return

    res = run_bayesian_strength_grid(
        active_outcomes_df=active_df,
        prog_map=name_to_prog,
        config=cfg,
        use_flat_prior=use_flat_prior,
        r_prior_mean=r_prior_mean,
        r_prior_std=r_prior_std,
        c_prior_mean=c_prior_mean,
        c_prior_std=c_prior_std,
    )

    st.divider()
    st.markdown("### 3. Calibrated Posterior Strength Estimates (80% Credible Interval)")

    k1, k2, k3 = st.columns(3)
    k1.metric("Posterior Research Strength", f"{res['r_mean']:.2f}", delta=f"80% Range: {res['r_low']:.2f} – {res['r_high']:.2f}", delta_color="off")
    k2.metric("Posterior Clinical Strength", f"{res['c_mean']:.2f}", delta=f"80% Range: {res['c_low']:.2f} – {res['c_high']:.2f}", delta_color="off")
    with k3:
        st.write("")
        if st.button("Apply Posterior Means to Simulator", type="primary", width="stretch"):
            st.session_state["sidebar_research_strength"] = round(res["r_mean"], 2)
            st.session_state["sidebar_clinical_strength"] = round(res["c_mean"], 2)
            st.success(f"Updated sidebar sliders to Research = {res['r_mean']:.2f}, Clinical = {res['c_mean']:.2f}!")
            st.rerun()

    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        st.markdown("**Research Strength Posterior Distribution**")
        st.area_chart(pd.DataFrame({"Research Strength": res["r_vals"], "Probability": res["r_marg"]}).set_index("Research Strength"))
    with chart_col2:
        st.markdown("**Clinical Strength Posterior Distribution**")
        st.area_chart(pd.DataFrame({"Clinical Strength": res["c_vals"], "Probability": res["c_marg"]}).set_index("Clinical Strength"))