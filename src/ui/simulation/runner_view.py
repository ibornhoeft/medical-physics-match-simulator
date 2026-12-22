"""
runner_view.py

Renders the primary simulation execution tab with live convergence updates,
SQLite trial pooling, rank-tier safety funnel, sensitivity sweep, and run history.
"""

from collections import Counter
from pathlib import Path
import csv
import time
import streamlit as st

from src.data.database import compute_config_hash, load_pooled_results, save_simulation_run
from src.data.program_repository import get_program_name
from src.models.config import SimulationConfig
from src.simulation.power import keep_awake
from src.simulation.simulation import run_single_simulation
from src.ui.programs.preferences_editor import load_preferences
from src.ui.simulation.helpers import (
    render_simulation_history,
    render_simulation_results,
    update_calibration_validation_outputs,
)


def _build_res_snapshot(
    *,
    config_hash: str,
    trials_completed: int,
    year: int,
    strength: float,
    matches: int,
    total_interviews: float,
    total_matched_rank: float,
    ranked_matches: int,
    matched_programs: Counter,
    interviewed_programs: Counter,
    matched_ranks_list: list[int],
    elapsed: float,
    calibration_mode: bool,
) -> dict:
    safe_trials = max(1, trials_completed)
    return {
        "pooled_run_count": 1,
        "config_hash": config_hash,
        "trials": trials_completed,
        "year": year,
        "strength": strength,
        "matches": matches,
        "match_probability": matches / safe_trials,
        "average_interviews": total_interviews / safe_trials,
        "average_matched_rank": total_matched_rank / ranked_matches if ranked_matches > 0 else None,
        "matched_programs": dict(matched_programs),
        "interviewed_programs": dict(interviewed_programs),
        "matched_ranks_list": list(matched_ranks_list),
        "runtime": elapsed,
        "calibration_mode": calibration_mode,
    }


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
    current_cfg.program_weight_overrides = dict(prefs.get("program_weight_overrides", {}))
    current_hash, _ = compute_config_hash(current_cfg, prefs, personalized=(not calibration_mode))

    existing_pool = load_pooled_results(current_hash) if not calibration_mode else None
    if existing_pool is not None:
        st.info(
            f"Found **{existing_pool['trials']:,} previously stored trials** across "
            f"**{existing_pool['pooled_run_count']} run(s)** in SQLite matching your exact current parameters & ROL."
        )

    if st.session_state.pop("sim_stopped", False):
        st.session_state.pop("active_sim_job", None)
        st.warning("Simulation stopped early. All completed trial batches have been saved.")

    btn_col1, btn_col2 = st.columns((1.2, 1.8))
    run_clicked = btn_col1.button("Run Simulation", type="primary", key="run_single_sim_btn")
    load_existing_clicked = (
        btn_col2.button("Load Stored Pooled Results Only", key="load_single_sim_btn") if existing_pool is not None else False
    )

    if load_existing_clicked and existing_pool is not None:
        st.session_state.pop("active_sim_job", None)
        st.session_state["sim_results"] = existing_pool

    status_placeholder = st.empty()
    results_placeholder = st.empty()

    if run_clicked:
        st.session_state.pop("sim_stopped", None)
        use_base = pool_matching_runs and (not calibration_mode) and (existing_pool is not None)
        base_trials = int(existing_pool["trials"]) if use_base else 0
        base_ranks = list(existing_pool.get("matched_ranks_list", [])) if use_base else []
        st.session_state["active_sim_job"] = {
            "config_hash": current_hash,
            "target_trials": int(current_cfg.trials),
            "completed_trials": 0,
            "live_step": 0,
            "matches": 0,
            "total_interviews": 0.0,
            "total_matched_rank": 0.0,
            "ranked_matches": 0,
            "matched_programs": Counter(),
            "interviewed_programs": Counter(),
            "cumulative_prog_apps": Counter(),
            "matched_ranks_list": [],
            "base_trials": base_trials,
            "base_runs": int(existing_pool.get("pooled_run_count", 1)) if use_base else 0,
            "base_matches": int(existing_pool["matches"]) if use_base else 0,
            "base_interviews": float(existing_pool["average_interviews"]) * base_trials if use_base else 0.0,
            "base_ranks": base_ranks,
            "base_rank_sum": sum(base_ranks),
            "base_rank_count": len(base_ranks),
            "base_matched_progs": Counter(existing_pool.get("matched_programs", {})) if use_base else Counter(),
            "base_interviewed_progs": Counter(existing_pool.get("interviewed_programs", {})) if use_base else Counter(),
        }

    job = st.session_state.get("active_sim_job")
    if job is not None and job["config_hash"] == current_hash:
        with keep_awake():
            start_time = time.perf_counter()
            last_flush_time = start_time
            n_trials = job["target_trials"]
            update_every = max(50, n_trials // 20)
            progress_bar = status_placeholder.progress(
                job["completed_trials"] / max(1, n_trials),
                text=f"Running {job['completed_trials']:,} / {n_trials:,} trials...",
            )
            last_result = None
            d_trials, d_matches, d_interviews, d_rank_sum, d_rank_cnt = 0, 0, 0.0, 0.0, 0
            d_m_progs, d_i_progs, d_ranks = Counter(), Counter(), []

            for trial in range(job["completed_trials"], n_trials):
                completed = trial + 1
                is_last_trial = completed == n_trials
                result = run_single_simulation(
                    current_cfg,
                    preferences=prefs if (not calibration_mode) else None,
                    personalized=(not calibration_mode),
                    run_validation=(calibration_mode and is_last_trial),
                )
                last_result = result
                job["completed_trials"] = completed
                d_trials += 1
                job["total_interviews"] += result["interviews"]
                d_interviews += result["interviews"]
                job["cumulative_prog_apps"].update(result.get("program_app_counts", {}))

                for pid in result.get("interviewed_programs", []):
                    job["interviewed_programs"][pid] += 1
                    d_i_progs[pid] += 1

                if result["matched"]:
                    job["matches"] += 1
                    d_matches += 1
                    if result["matched_program"] is not None:
                        job["matched_programs"][result["matched_program"]] += 1
                        d_m_progs[result["matched_program"]] += 1
                    if result["matched_rank"] is not None:
                        job["total_matched_rank"] += result["matched_rank"]
                        job["ranked_matches"] += 1
                        job["matched_ranks_list"].append(result["matched_rank"])
                        d_rank_sum += result["matched_rank"]
                        d_rank_cnt += 1
                        d_ranks.append(result["matched_rank"])

                if completed % update_every == 0 or is_last_trial:
                    now = time.perf_counter()
                    elapsed_so_far = now - start_time

                    if d_trials > 0 and not calibration_mode:
                        chunk_cfg = SimulationConfig(**vars(current_cfg))
                        chunk_cfg.trials = d_trials
                        chunk_snap = _build_res_snapshot(
                            config_hash=current_hash,
                            trials_completed=d_trials,
                            year=current_cfg.year,
                            strength=current_cfg.applicant_strength,
                            matches=d_matches,
                            total_interviews=d_interviews,
                            total_matched_rank=d_rank_sum,
                            ranked_matches=d_rank_cnt,
                            matched_programs=d_m_progs,
                            interviewed_programs=d_i_progs,
                            matched_ranks_list=d_ranks,
                            elapsed=now - last_flush_time,
                            calibration_mode=False,
                        )
                        save_simulation_run(config=chunk_cfg, preferences=prefs, sim_res=chunk_snap)
                        d_trials, d_matches, d_interviews, d_rank_sum, d_rank_cnt = 0, 0, 0.0, 0.0, 0
                        d_m_progs, d_i_progs, d_ranks = Counter(), Counter(), []
                        last_flush_time = now

                    live_snapshot = _build_res_snapshot(
                        config_hash=current_hash,
                        trials_completed=job["base_trials"] + completed,
                        year=current_cfg.year,
                        strength=current_cfg.applicant_strength,
                        matches=job["base_matches"] + job["matches"],
                        total_interviews=job["base_interviews"] + job["total_interviews"],
                        total_matched_rank=job["base_rank_sum"] + job["total_matched_rank"],
                        ranked_matches=job["base_rank_count"] + job["ranked_matches"],
                        matched_programs=job["base_matched_progs"] + job["matched_programs"],
                        interviewed_programs=job["base_interviewed_progs"] + job["interviewed_programs"],
                        matched_ranks_list=job["base_ranks"] + job["matched_ranks_list"],
                        elapsed=elapsed_so_far,
                        calibration_mode=calibration_mode,
                    )
                    live_snapshot["pooled_run_count"] = job["base_runs"] + 1
                    st.session_state["sim_results"] = live_snapshot

                    progress_bar.progress(
                        completed / n_trials,
                        text=f"Running {completed:,} / {n_trials:,} trials ({elapsed_so_far:.1f}s)...",
                    )
                    if not is_last_trial:
                        job["live_step"] += 1
                        with results_placeholder.container():
                            render_simulation_results(
                                live_snapshot, prefs, key_prefix=f"sim_live_{job['live_step']}", is_live=True
                            )

            elapsed = time.perf_counter() - start_time
            status_placeholder.empty()

            if calibration_mode:
                single_run_res = _build_res_snapshot(
                    config_hash=current_hash,
                    trials_completed=n_trials,
                    year=current_cfg.year,
                    strength=current_cfg.applicant_strength,
                    matches=job["matches"],
                    total_interviews=job["total_interviews"],
                    total_matched_rank=job["total_matched_rank"],
                    ranked_matches=job["ranked_matches"],
                    matched_programs=job["matched_programs"],
                    interviewed_programs=job["interviewed_programs"],
                    matched_ranks_list=job["matched_ranks_list"],
                    elapsed=elapsed,
                    calibration_mode=True,
                )
                save_simulation_run(config=current_cfg, preferences=prefs, sim_res=single_run_res)
                st.session_state["sim_results"] = single_run_res
                if last_result and last_result.get("calibration_metrics"):
                    cal_metrics = last_result["calibration_metrics"]
                    update_calibration_validation_outputs(cal_metrics, job["cumulative_prog_apps"], n_trials)
                    st.session_state["latest_calibration_metrics"] = cal_metrics
            elif pool_matching_runs:
                pooled = load_pooled_results(current_hash)
                if pooled is not None:
                    st.session_state["sim_results"] = pooled

            output_dir = Path("data/outputs/ranking_simulations")
            output_dir.mkdir(parents=True, exist_ok=True)
            displayed_res = st.session_state["sim_results"]
            disp_trials = max(1, displayed_res["trials"])
            with open(output_dir / "streamlit_results.csv", "w", newline="", encoding="utf-8") as csvfile:
                writer = csv.writer(csvfile)
                writer.writerow(("program", "probability"))
                for pid, count in displayed_res["matched_programs"].items():
                    writer.writerow((get_program_name(pid), count / disp_trials))

            st.session_state.pop("active_sim_job", None)
    elif job is not None:
        # User changed sidebar parameters mid-run; clear stale job cleanly
        st.session_state.pop("active_sim_job", None)
        st.info("Previous run interrupted by parameter change; completed batches were saved to SQLite.")

    sim_res = st.session_state.get("sim_results")
    if sim_res is not None:
        with results_placeholder.container():
            render_simulation_results(sim_res, prefs, key_prefix="sim_final")

    render_simulation_history()