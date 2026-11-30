"""
simulation_helpers.py

Display and post-processing helpers for the simulation runner tab.
"""

from collections import Counter
from copy import deepcopy
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd
import streamlit as st

from src.models.config import SimulationConfig
from src.data.database import DATABASE_FILE, initialize_database
from src.data.program_loader import load_programs
from src.simulation.simulation import run_single_simulation
from src.data.database import save_simulation_run, load_pooled_results, compute_config_hash
from src.simulation.power import keep_awake

def update_calibration_validation_outputs(
    cal_metrics: dict,
    cumulative_prog_apps: Counter,
    trials: int,
) -> None:
    avg_apps_map = {
        prog: total / trials for prog, total in cumulative_prog_apps.items()
    }

    val_df = cal_metrics.get("program_demand_validation_df")
    if val_df is not None and not val_df.empty:
        val_df["Simulated Applications"] = (
            val_df["Program"].map(avg_apps_map).fillna(0.0)
        )
        sim_total = val_df["Simulated Applications"].sum()
        hist_total = val_df["Historical Applications"].sum()

        val_df["Simulated Applicant Ratio"] = (
            val_df["Simulated Applications"] / sim_total if sim_total > 0 else 0.0
        )
        val_df["Scaled Simulated Applications"] = (
            val_df["Simulated Applicant Ratio"] * hist_total
        )
        val_df["Absolute Error"] = (
            val_df["Simulated Applicant Ratio"] - val_df["Historical Applicant Ratio"]
        ).abs()

        cal_metrics["overall_error"] = float(val_df["Absolute Error"].mean())
        cal_metrics["error_summary"] = (
            val_df.groupby("Historical Reliability")["Absolute Error"]
            .mean()
            .to_dict()
        )
        val_df.to_csv("data/outputs/program_validation.csv", index=False)

    grp_df = cal_metrics.get("group_validation_df")
    if grp_df is not None and not grp_df.empty:
        full_df = cal_metrics.get("program_demand_df")
        if full_df is not None and not full_df.empty:
            full_df["Avg Simulated"] = (
                full_df["Program"].map(avg_apps_map).fillna(0.0)
            )
            group_sums = (
                full_df[full_df["Participated"] == True]
                .groupby("Historical Group")["Avg Simulated"]
                .sum()
            )
            grp_df["Simulated Applications"] = (
                grp_df["Historical Group"].map(group_sums).fillna(0.0)
            )
            grp_df["Absolute Error"] = (
                grp_df["Simulated Applications"] - grp_df["Historical Applications"]
            ).abs()
            grp_df.to_csv("data/outputs/group_validation.csv", index=False)

def render_simulation_results(sim_res: dict, prefs: dict) -> None:
    n_trials = sim_res["trials"]
    match_prob = sim_res["match_probability"]
    unmatched_prob = 1.0 - match_prob

    st.divider()

    if sim_res.get("pooled_run_count", 1) > 1:
        st.caption(
            f"Showing pooled results across **{sim_res['pooled_run_count']} runs** "
            f"(**{n_trials:,} total trials**, hash `{sim_res.get('config_hash', '')[:10]}`)"
        )
    else:
        st.caption(
            f"Showing **{n_trials:,} trials** (hash `{sim_res.get('config_hash', '')[:10]}`)"
        )

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Overall Match Odds", f"{100 * match_prob:.1f}%")
    with col2:
        st.metric("Unmatched Risk", f"{100 * unmatched_prob:.1f}%")
    with col3:
        st.metric("Avg Interviews", f"{sim_res['average_interviews']:.2f}")
    with col4:
        avg_rank = sim_res["average_matched_rank"]
        st.metric(
            "Avg Matched Rank",
            f"#{avg_rank:.1f}" if avg_rank is not None else "N/A",
        )

    if not sim_res["calibration_mode"]:
        ranked_list = prefs.get("ranking", [])
        st.subheader("Cumulative Odds by Customizable Rank Tier")

        tier1_cutoff = int(prefs.get("tier1_cutoff", 15))
        tier2_cutoff = int(prefs.get("tier2_cutoff", 20))
        ranks_won = sim_res["matched_ranks_list"]

        tier1_prob = sum(1 for r in ranks_won if r <= tier1_cutoff) / n_trials
        tier2_only_prob = sum(
            1 for r in ranks_won if tier1_cutoff < r <= tier2_cutoff
        ) / n_trials
        safety_only_prob = max(0.0, match_prob - tier1_prob - tier2_only_prob)

        safety_start = tier2_cutoff + 1
        safety_end = len(ranked_list)

        if safety_start > safety_end:
            safety_label = "Safety (None)"
        elif safety_start == safety_end:
            safety_label = f"Safety (Rank {safety_end})"
        else:
            safety_label = f"Safety (Ranks {safety_start}–{safety_end})"

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric(f"Tier 1 (Ranks 1–{tier1_cutoff})", f"{100 * tier1_prob:.1f}%")
        with m2:
            st.metric(
                f"Tier 2 (Ranks {tier1_cutoff + 1}–{tier2_cutoff})",
                f"{100 * tier2_only_prob:.1f}%",
            )
        with m3:
            st.metric(safety_label, f"{100 * safety_only_prob:.1f}%")
        with m4:
            st.metric("Unmatched", f"{100 * unmatched_prob:.1f}%")

        st.subheader("Program-by-Program Funnel & Cumulative Safety Curve")

        loaded_progs = load_programs(year=sim_res["year"], match_only=False)
        prog_meta = {p.name: p for p in loaded_progs.values()}

        funnel_rows = []
        cumulative_prob = 0.0

        for idx, prog_name in enumerate(ranked_list, start=1):
            int_prob = sim_res["interviewed_programs"].get(prog_name, 0) / n_trials
            m_prob = sim_res["matched_programs"].get(prog_name, 0) / n_trials
            cumulative_prob += m_prob

            meta = prog_meta.get(prog_name)
            track = meta.track if meta else "-"
            positions = meta.positions if meta else 0
            phd_only = getattr(meta, "phd_required", False) if meta else False

            funnel_rows.append(
                {
                    "Rank": idx,
                    "Program": prog_name,
                    "Track": track,
                    "Positions": positions,
                    "PhD Only": "Yes" if phd_only else "No",
                    "Interview %": round(100 * int_prob, 1),
                    "Match %": round(100 * m_prob, 1),
                    "Cumulative Match %": round(100 * cumulative_prob, 1),
                }
            )

        funnel_df = pd.DataFrame(funnel_rows)

        if not funnel_df.empty:
            funnel_df.to_csv(
                "data/outputs/ranking_simulations/streamlit_funnel.csv",
                index=False,
            )
            st.line_chart(funnel_df.set_index("Rank")["Cumulative Match %"])
            st.dataframe(funnel_df, width="stretch", hide_index=True)
    else:
        dest_rows = [
            {"Program": prog, "Probability": round(100 * count / n_trials, 2)}
            for prog, count in Counter(sim_res["matched_programs"]).most_common()
        ]
        destination_df = pd.DataFrame(dest_rows)
        st.subheader("Simulated Match Destinations")
        st.dataframe(destination_df, width="stretch", hide_index=True)


def render_strength_sweep(
    base_config: SimulationConfig,
    prefs: dict,
    pool_matching_runs: bool = True,
) -> None:
    sweep_csv_path = Path("data/outputs/ranking_simulations/streamlit_strength_sweep.csv")
    
    st.divider()
    st.subheader("Strength Sensitivity Sweep (2027 Strategy)")

    sweep_axis = "Overall Strength"
    if base_config.use_two_factor_strength:
        sweep_axis = st.radio(
            "Sweep Mode",
            options=(
                "Sweep Both Independently",
                "Sweep Research (fix Clinical)",
                "Sweep Clinical (fix Research)", 
            ),
            horizontal=True,
            key="sweep_axis_radio",
        )

    grid_pairs: list[tuple[float, float]] = []

    if not base_config.use_two_factor_strength:
        c1, c2, c3 = st.columns(3)
        with c1:
            s_min = st.number_input("Min Strength", 0.10, 0.90, 0.50, 0.05, key="sw_ov_min")
        with c2:
            s_max = st.number_input("Max Strength", s_min, 0.95, 0.90, 0.05, key="sw_ov_max")
        with c3:
            sweep_trials = st.number_input("New Trials / Point", 50, 2000, 250, 50, key="sw_trials")
        vals = np.round(np.arange(s_min, s_max + 0.001, 0.05), 2)
        grid_pairs = [(float(v), float(v)) for v in vals]

    elif sweep_axis == "Sweep Both Independently":
            c1, c2, c3, c4, c5 = st.columns(5)
            with c1:
                r_min = st.number_input("Min Research", 0.10, 0.95, 0.60, 0.05, key="sw_b_rmin")
            with c2:
                r_max = st.number_input("Max Research", r_min, 0.99, 0.85, 0.05, key="sw_b_rmax")
            with c3:
                c_min = st.number_input("Min Clinical", 0.05, 0.90, 0.15, 0.05, key="sw_b_cmin")
            with c4:
                c_max = st.number_input("Max Clinical", c_min, 0.95, 0.30, 0.05, key="sw_b_cmax")
            with c5:
                sweep_trials = st.number_input("New Trials / Point", 50, 2000, 200, 50, key="sw_trials")
            r_vals = np.round(np.arange(r_min, r_max + 0.001, 0.05), 2)
            c_vals = np.round(np.arange(c_min, c_max + 0.001, 0.05), 2)
            grid_pairs = [(float(r), float(c)) for r in r_vals for c in c_vals]

    elif sweep_axis == "Sweep Research (fix Clinical)":
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            r_min = st.number_input("Min Research", 0.10, 0.95, 0.50, 0.05, key="sw_r_min")
        with c2:
            r_max = st.number_input("Max Research", r_min, 0.99, 0.90, 0.05, key="sw_r_max")
        with c3:
            c_fixed = st.number_input(
                "Fixed Clinical",
                0.05,
                0.95,
                float(base_config.clinical_strength),
                0.05,
                key="sw_c_fix",
            )
        with c4:
            sweep_trials = st.number_input("New Trials / Point", 50, 2000, 250, 50, key="sw_trials")
        r_vals = np.round(np.arange(r_min, r_max + 0.001, 0.05), 2)
        grid_pairs = [(float(r), round(float(c_fixed), 2)) for r in r_vals]

    else:
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            c_min = st.number_input("Min Clinical", 0.05, 0.90, 0.10, 0.05, key="sw_c_min")
        with c2:
            c_max = st.number_input("Max Clinical", c_min, 0.95, 0.40, 0.05, key="sw_c_max")
        with c3:
            r_fixed = st.number_input(
                "Fixed Research",
                0.10,
                0.99,
                float(base_config.research_strength),
                0.05,
                key="sw_r_fix",
            )
        with c4:
            sweep_trials = st.number_input("New Trials / Point", 50, 2000, 250, 50, key="sw_trials")
        c_vals = np.round(np.arange(c_min, c_max + 0.001, 0.05), 2)
        grid_pairs = [(round(float(r_fixed), 2), float(c)) for c in c_vals]

    st.caption(f"Sweep grid contains **{len(grid_pairs)} point(s)** ({len(grid_pairs) * int(sweep_trials):,} total new trials).")

    if st.button("Run Strength Sweep", key="run_sweep_btn"):
        with keep_awake():
            sweep_rows = []
            sweep_progress = st.progress(0)

            for idx, (r_val, c_val) in enumerate(grid_pairs):
                sweep_cfg = deepcopy(base_config)
                sweep_cfg.year = 2027
                sweep_cfg.trials = int(sweep_trials)
                sweep_cfg.research_strength = r_val
                sweep_cfg.clinical_strength = c_val
                sweep_cfg.applicant_strength = round(0.5 * (r_val + c_val), 3)

                s_matches = 0
                s_interviews = 0
                s_ranks = []
                s_matched_progs = Counter()
                s_interviewed_progs = Counter()

                for _ in range(int(sweep_trials)):
                    res = run_single_simulation(
                        sweep_cfg,
                        preferences=prefs,
                        personalized=True,
                        run_validation=False,
                    )
                    s_interviews += res["interviews"]
                    for p_name in res.get("interviewed_programs", []):
                        s_interviewed_progs[p_name] += 1
                    if res["matched"]:
                        s_matches += 1
                        if res["matched_program"] is not None:
                            s_matched_progs[res["matched_program"]] += 1
                        if res["matched_rank"] is not None:
                            s_ranks.append(res["matched_rank"])

                pt_hash, _ = compute_config_hash(sweep_cfg, prefs, personalized=True)
                single_pt = {
                    "config_hash": pt_hash,
                    "trials": int(sweep_trials),
                    "year": 2027,
                    "strength": sweep_cfg.applicant_strength,
                    "matches": s_matches,
                    "match_probability": s_matches / sweep_trials,
                    "average_interviews": s_interviews / sweep_trials,
                    "matched_programs": dict(s_matched_progs),
                    "interviewed_programs": dict(s_interviewed_progs),
                    "matched_ranks_list": s_ranks,
                    "runtime": 0.0,
                    "calibration_mode": False,
                }
                save_simulation_run(sweep_cfg, prefs, single_pt)

                disp = (
                    load_pooled_results(pt_hash) if pool_matching_runs else single_pt
                ) or single_pt

                avg_rank = disp.get("average_matched_rank")
                if avg_rank is None and s_ranks:
                    avg_rank = sum(s_ranks) / len(s_ranks)

                sweep_rows.append(
                    {
                        "Profile": f"R={r_val:.2f} / C={c_val:.2f}",
                        "Research": r_val,
                        "Clinical": c_val,
                        "Total Trials": int(disp["trials"]),
                        "Match Odds (%)": round(100 * disp["match_probability"], 1),
                        "Unmatched Risk (%)": round(100 * (1.0 - disp["match_probability"]), 1),
                        "Avg Interviews": round(disp["average_interviews"], 2),
                        "Avg Matched Rank": round(avg_rank, 1) if avg_rank else None,
                    }
                )
                sweep_progress.progress((idx + 1) / len(grid_pairs))

            sweep_df = pd.DataFrame(sweep_rows)
            st.session_state["sweep_df"] = sweep_df

            sweep_csv_path.parent.mkdir(parents=True, exist_ok=True)
            sweep_df.to_csv(sweep_csv_path, index=False)


    if "sweep_df" not in st.session_state and sweep_csv_path.exists():
        st.session_state["sweep_df"] = pd.read_csv(sweep_csv_path)

    if "sweep_df" in st.session_state:
        sweep_df = st.session_state["sweep_df"]
        n_research = sweep_df["Research"].nunique()
        n_clinical = sweep_df["Clinical"].nunique()

        if n_research > 1 and n_clinical > 1:
            st.markdown("#### 2D Strength Matrix & Heatmap")
            color_metric = st.selectbox(
                "Color Heatmap By",
                options=(
                    "Match Odds (%)",
                    "Avg Interviews",
                    "Avg Matched Rank",
                    "Unmatched Risk (%)",
                ),
                key="sweep_heatmap_color_metric",
            )

            color_grid = sweep_df.pivot(
                index="Research",
                columns="Clinical",
                values=color_metric,
            ).sort_index(ascending=False)

            odds_grid = sweep_df.pivot(
                index="Research",
                columns="Clinical",
                values="Match Odds (%)",
            ).sort_index(ascending=False)

            int_grid = sweep_df.pivot(
                index="Research",
                columns="Clinical",
                values="Avg Interviews",
            ).sort_index(ascending=False)

            rank_grid = sweep_df.pivot(
                index="Research",
                columns="Clinical",
                values="Avg Matched Rank",
            ).sort_index(ascending=False)

            trials_grid = sweep_df.pivot(
                index="Research",
                columns="Clinical",
                values="Total Trials",
            ).sort_index(ascending=False)

            display_grid = pd.DataFrame(
                index=odds_grid.index,
                columns=odds_grid.columns,
                dtype=object,
            )
            for r_idx in odds_grid.index:
                for c_idx in odds_grid.columns:
                    m_val = odds_grid.loc[r_idx, c_idx]
                    i_val = int_grid.loc[r_idx, c_idx]
                    rk_val = rank_grid.loc[r_idx, c_idx]
                    tr_val = int(trials_grid.loc[r_idx, c_idx])
                    rk_str = f"#{rk_val:.1f}" if pd.notna(rk_val) else "N/A"
                    display_grid.loc[r_idx, c_idx] = (
                        f"<b>{m_val:.1f}% Match</b><br>"
                        f"<span style='font-size:0.84em; opacity:0.88;'>"
                        f"{i_val:.1f} Int | {rk_str} | n={tr_val:,}</span>"
                    )

            row_labels = [f"Research = {r:.2f}" for r in display_grid.index]
            col_labels = [f"Clinical = {c:.2f}" for c in display_grid.columns]
            display_grid.index = row_labels
            display_grid.columns = col_labels
            color_grid.index = row_labels
            color_grid.columns = col_labels

            vals = color_grid.to_numpy(dtype=float)
            v_min = float(np.nanmin(vals))
            v_max = float(np.nanmax(vals))
            span = max(1e-9, v_max - v_min)

            if color_metric == "Avg Interviews":
                rgb = "2, 132, 199"
                invert = False
            elif color_metric == "Avg Matched Rank":
                rgb = "22, 163, 74"
                invert = True
            elif color_metric == "Unmatched Risk (%)":
                rgb = "220, 38, 38"
                invert = False
            else:
                rgb = "22, 163, 74"
                invert = False

            def _theme_adaptive_shade(_df: pd.DataFrame) -> pd.DataFrame:
                styles = pd.DataFrame("", index=_df.index, columns=_df.columns)
                for r_name in _df.index:
                    for c_name in _df.columns:
                        raw = color_grid.loc[r_name, c_name]
                        if pd.isna(raw):
                            alpha = 0.08
                        else:
                            norm_val = (float(raw) - v_min) / span
                            if invert:
                                norm_val = 1.0 - norm_val
                            alpha = 0.10 + 0.36 * norm_val
                        styles.loc[r_name, c_name] = (
                            f"background-color: rgba({rgb}, {alpha:.3f}); "
                            "color: var(--text-color);"
                        )
                return styles

            styled_matrix = (
                display_grid.style.apply(_theme_adaptive_shade, axis=None)
                .set_properties(
                    **{
                        "text-align": "center",
                        "padding": "10px 14px",
                        "border": "1px solid rgba(128, 128, 128, 0.28)",
                        "line-height": "1.35",
                    }
                )
                .set_table_styles(
                    [
                        {
                            "selector": "th",
                            "props": [
                                ("background-color", "var(--secondary-background-color)"),
                                ("color", "var(--text-color)"),
                                ("font-weight", "600"),
                                ("padding", "8px 12px"),
                                ("border", "1px solid rgba(128, 128, 128, 0.28)"),
                                ("text-align", "center"),
                            ],
                        },
                        {
                            "selector": "table",
                            "props": [
                                ("background-color", "transparent"),
                                ("border-collapse", "collapse"),
                                ("width", "100%"),
                                ("margin-bottom", "12px"),
                            ],
                        },
                    ]
                )
            )

            st.markdown(styled_matrix.to_html(), unsafe_allow_html=True)

            with st.expander("View Raw Sweep Table"):
                st.dataframe(sweep_df, width="stretch", hide_index=True)
        else:
            st.line_chart(sweep_df.set_index("Profile")["Match Odds (%)"])
            st.dataframe(sweep_df, width="stretch", hide_index=True)


def render_simulation_history() -> None:
    with st.expander("Past Simulation History (SQLite)"):
        initialize_database()
        conn = sqlite3.connect(DATABASE_FILE)
        try:
            history_df = pd.read_sql_query(
                """
                SELECT
                    id,
                    timestamp,
                    SUBSTR(config_hash, 1, 10) AS param_hash,
                    CASE WHEN personalized = 1 THEN 'Personal' ELSE 'Calibration' END AS mode,
                    year,
                    trials,
                    research_strength,
                    clinical_strength,
                    interviews_per_position,
                    ranking_count,
                    ROUND(100.0 * match_probability, 1) AS match_pct,
                    ROUND(avg_interviews, 2) AS avg_interviews,
                    ROUND(avg_matched_rank, 1) AS avg_rank
                FROM simulation_runs
                ORDER BY id DESC
                """,
                conn,
            )
            if history_df.empty:
                st.info("No simulation history found yet.")
            else:
                st.dataframe(history_df, width="stretch", hide_index=True)
        except Exception as e:
            st.info(f"No simulation history found yet.\n\n{e}")
        finally:
            conn.close()
