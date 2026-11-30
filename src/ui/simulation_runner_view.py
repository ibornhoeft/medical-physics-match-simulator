"""
simulation_runner_view.py

Renders the primary simulation execution tab, SQLite trial pooling,
rank-tier safety funnel, sensitivity sweep, and SQLite run history.
"""

from collections import Counter
from pathlib import Path
import csv
import time

import streamlit as st

from src.simulation.power import keep_awake
from src.models.config import SimulationConfig
from src.data.database import (
    compute_config_hash,
    load_pooled_results,
    save_simulation_run,
)
from src.simulation.simulation import run_single_simulation
from src.ui.preferences_editor import load_preferences
from src.ui.simulation_helpers import (
    render_simulation_history,
    render_simulation_results,
    render_strength_sweep,
    update_calibration_validation_outputs,
)


def render_simulation_runner_view(
    current_cfg: SimulationConfig,
    calibration_mode: bool,
    pool_matching_runs: bool,
) -> None:
    if calibration_mode:
        st.subheader(f"Calibration Replay — {current_cfg.year} Match Cycle")
    else:
        st.subheader("2027 Personal Match Strategy Simulator")

    prefs = load_preferences()
    current_cfg.program_weight_overrides = dict(
        prefs.get("program_weight_overrides", {})
    )

    current_hash, _ = compute_config_hash(
        current_cfg,
        prefs,
        personalized=(not calibration_mode),
    )

    existing_pool = load_pooled_results(current_hash) if not calibration_mode else None
    if existing_pool is not None:
        st.info(
            f"Found **{existing_pool['trials']:,} previously stored trials** across "
            f"**{existing_pool['pooled_run_count']} run(s)** in SQLite matching your exact current parameters & ROL."
        )

    btn_col1, btn_col2 = st.columns((1.2, 1.8))
    with btn_col1:
        run_clicked = st.button("Run Simulation", type="primary")
    with btn_col2:
        load_existing_clicked = (
            st.button("Load Stored Pooled Results Only")
            if existing_pool is not None
            else False
        )

    if load_existing_clicked and existing_pool is not None:
        st.session_state["sim_results"] = existing_pool

    if run_clicked:
        with keep_awake():
            start_time = time.perf_counter()
            n_trials = int(current_cfg.trials)

            matches = 0
            total_interviews = 0
            total_matched_rank = 0
            ranked_matches = 0
            matched_programs = Counter()
            interviewed_programs = Counter()
            cumulative_prog_apps = Counter()
            matched_ranks_list = []

            progress_bar = st.progress(0)
            last_result = None

            for trial in range(n_trials):
                is_last_trial = trial == (n_trials - 1)

                result = run_single_simulation(
                    current_cfg,
                    preferences=prefs if (not calibration_mode) else None,
                    personalized=(not calibration_mode),
                    run_validation=(calibration_mode and is_last_trial),
                )
                last_result = result

                total_interviews += result["interviews"]
                cumulative_prog_apps.update(result.get("program_app_counts", {}))

                for prog_name in result.get("interviewed_programs", []):
                    interviewed_programs[prog_name] += 1

                if result["matched"]:
                    matches += 1
                    if result["matched_program"] is not None:
                        matched_programs[result["matched_program"]] += 1
                    if result["matched_rank"] is not None:
                        total_matched_rank += result["matched_rank"]
                        ranked_matches += 1
                        matched_ranks_list.append(result["matched_rank"])

                progress_bar.progress((trial + 1) / n_trials)

            elapsed = time.perf_counter() - start_time


        single_run_res = {
            "pooled_run_count": 1,
            "config_hash": current_hash,
            "trials": n_trials,
            "year": current_cfg.year,
            "strength": current_cfg.applicant_strength,
            "matches": matches,
            "match_probability": matches / n_trials,
            "average_interviews": total_interviews / n_trials,
            "average_matched_rank": (
                total_matched_rank / ranked_matches if ranked_matches > 0 else None
            ),
            "matched_programs": dict(matched_programs),
            "interviewed_programs": dict(interviewed_programs),
            "matched_ranks_list": matched_ranks_list,
            "runtime": elapsed,
            "calibration_mode": calibration_mode,
        }

        saved_hash = save_simulation_run(
            config=current_cfg,
            preferences=prefs,
            sim_res=single_run_res,
        )

        if pool_matching_runs and not calibration_mode:
            pooled = load_pooled_results(saved_hash)
            st.session_state["sim_results"] = (
                pooled if pooled is not None else single_run_res
            )
        else:
            st.session_state["sim_results"] = single_run_res

        if (
            calibration_mode
            and last_result is not None
            and last_result.get("calibration_metrics") is not None
        ):
            cal_metrics = last_result["calibration_metrics"]
            update_calibration_validation_outputs(
                cal_metrics=cal_metrics,
                cumulative_prog_apps=cumulative_prog_apps,
                trials=n_trials,
            )
            st.session_state["latest_calibration_metrics"] = cal_metrics

        output_dir = Path("data/outputs/ranking_simulations")
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / "streamlit_results.csv"

        displayed_res = st.session_state["sim_results"]
        disp_trials = max(1, displayed_res["trials"])
        with open(output_file, "w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(("program", "probability"))
            for program, count in displayed_res["matched_programs"].items():
                writer.writerow((program, count / disp_trials))

    sim_res = st.session_state.get("sim_results")
    if sim_res is not None:
        render_simulation_results(sim_res, prefs)

    if not calibration_mode:
        render_strength_sweep(current_cfg, prefs, pool_matching_runs=pool_matching_runs)

    render_simulation_history()