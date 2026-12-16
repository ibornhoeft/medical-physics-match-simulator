from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import fields
import os
import threading
from typing import Optional
import uuid

from api.schemas.simulation import SimulationConfigPayload
from src.data.applicant_loader import load_applicant_preferences, normalize_preferences_dict
from src.data.database import (
    compute_config_hash,
    get_connection,
    initialize_database,
    load_pooled_results,
    save_simulation_run,
)
from src.models.config import SimulationConfig
from src.simulation.simulation import run_paired_simulation, run_single_simulation


def build_sim_config(payload: SimulationConfigPayload) -> SimulationConfig:
    cfg = SimulationConfig()
    valid_fields = {f.name for f in fields(SimulationConfig)}
    for key, val in payload.model_dump().items():
        if key in valid_fields and val is not None:
            setattr(cfg, key, val)
    if cfg.use_two_factor_strength:
        cfg.applicant_strength = round(0.5 * (cfg.research_strength + cfg.clinical_strength), 3)
    return cfg


def resolve_effective_preferences(payload: SimulationConfigPayload) -> dict:
    if payload.preferences_override is not None:
        return normalize_preferences_dict(payload.preferences_override)
    return load_applicant_preferences()


def point_config(base_config: SimulationConfig, r_val: float, c_val: float, trials: int) -> SimulationConfig:
    cfg = deepcopy(base_config)
    cfg.year = base_config.year
    cfg.trials = trials
    cfg.use_two_factor_strength = True
    cfg.research_strength = r_val
    cfg.clinical_strength = c_val
    cfg.applicant_strength = round(0.5 * (r_val + c_val), 3)
    return cfg


def merge_snapshots(prev: Optional[dict], batch: dict) -> dict:
    if prev is None:
        return dict(batch)
    tot_t = prev["trials"] + batch["trials"]
    tot_m = prev["matches"] + batch["matches"]
    tot_int = prev["average_interviews"] * prev["trials"] + batch["average_interviews"] * batch["trials"]
    ranks = list(prev.get("matched_ranks_list", [])) + list(batch.get("matched_ranks_list", []))
    return {
        **batch,
        "trials": tot_t,
        "matches": tot_m,
        "match_probability": tot_m / max(1, tot_t),
        "average_interviews": tot_int / max(1, tot_t),
        "average_matched_rank": (sum(ranks) / len(ranks)) if ranks else None,
        "matched_programs": dict(Counter(prev.get("matched_programs", {})) + Counter(batch.get("matched_programs", {}))),
        "interviewed_programs": dict(Counter(prev.get("interviewed_programs", {})) + Counter(batch.get("interviewed_programs", {}))),
        "matched_ranks_list": ranks,
    }


def _aggregate_outcomes(outcomes: list[dict], year: int, strength: float, personalized: bool) -> dict:
    n = len(outcomes)
    matches = 0
    interviews = 0
    ranks: list[int] = []
    m_progs: Counter[int] = Counter()
    i_progs: Counter[int] = Counter()

    for res in outcomes:
        interviews += int(res["interviews"])
        i_progs.update(res.get("interviewed_programs", []))
        if res["matched"]:
            matches += 1
            if res["matched_program"] is not None:
                m_progs[res["matched_program"]] += 1
            if res["matched_rank"] is not None:
                ranks.append(res["matched_rank"])

    return {
        "trials": n,
        "year": year,
        "strength": strength,
        "matches": matches,
        "match_probability": matches / max(1, n),
        "average_interviews": interviews / max(1, n),
        "average_matched_rank": (sum(ranks) / len(ranks)) if ranks else None,
        "matched_programs": dict(m_progs),
        "interviewed_programs": dict(i_progs),
        "matched_ranks_list": ranks,
        "runtime": 0.0,
        "calibration_mode": not personalized,
    }


# --- Top-level picklable worker entrypoints ---

def _worker_single_batch(args: tuple[SimulationConfig, int, dict, bool]) -> dict:
    cfg, batch_trials, prefs, personalized = args
    outcomes = [
        run_single_simulation(cfg, preferences=prefs, personalized=personalized, run_validation=False)
        for _ in range(batch_trials)
    ]
    return _aggregate_outcomes(outcomes, cfg.year, cfg.applicant_strength, personalized)


def _worker_paired_batch(args: tuple[SimulationConfig, int, dict, dict]) -> tuple[dict, dict]:
    cfg, batch_trials, base_prefs, wi_prefs = args
    base_list: list[dict] = []
    wi_list: list[dict] = []
    for _ in range(batch_trials):
        res_a, res_b = run_paired_simulation(cfg, base_prefs, wi_prefs)
        base_list.append(res_a)
        wi_list.append(res_b)
    return (
        _aggregate_outcomes(base_list, cfg.year, cfg.applicant_strength, True),
        _aggregate_outcomes(wi_list, cfg.year, cfg.applicant_strength, True),
    )


def _worker_sweep_batch(args: tuple[SimulationConfig, float, float, int, dict]) -> tuple[tuple[float, float], dict]:
    base_cfg, r_val, c_val, batch_trials, prefs = args
    cfg = point_config(base_cfg, r_val, c_val, batch_trials)
    outcomes = [
        run_single_simulation(cfg, preferences=prefs, personalized=True, run_validation=False)
        for _ in range(batch_trials)
    ]
    return (r_val, c_val), _aggregate_outcomes(outcomes, cfg.year, cfg.applicant_strength, True)


def find_all_cached_sweep_points(base_config: SimulationConfig, prefs: dict) -> dict[tuple[float, float], dict]:
    initialize_database()
    conn = get_connection()
    distinct_rc = conn.execute(
        "SELECT DISTINCT research_strength, clinical_strength FROM simulation_runs WHERE personalized = 1 AND year = ?",
        (int(base_config.year),),
    ).fetchall()
    conn.close()

    cached: dict[tuple[float, float], dict] = {}
    for r_raw, c_raw in distinct_rc:
        r_val, c_val = round(float(r_raw), 2), round(float(c_raw), 2)
        pt_hash, _ = compute_config_hash(point_config(base_config, r_val, c_val, 100), prefs, personalized=True)
        pooled = load_pooled_results(pt_hash)
        if pooled is not None:
            cached[(r_val, c_val)] = pooled
    return dict(sorted(cached.items()))


def finalize_sweep_cell(
    base_config: SimulationConfig,
    r_val: float,
    c_val: float,
    new_run: dict,
    prefs: dict,
    pool_matching_runs: bool,
) -> dict:
    cfg = point_config(base_config, r_val, c_val, new_run["trials"])
    pt_hash = save_simulation_run(cfg, prefs, new_run)
    new_run["config_hash"] = pt_hash
    if pool_matching_runs:
        return load_pooled_results(pt_hash) or new_run
    return new_run


class WorkerPoolManager:
    def __init__(self, max_workers: Optional[int] = None) -> None:
        cpu_count = os.cpu_count() or 2
        self.max_workers = max_workers or max(1, min(cpu_count - 1, 8))
        self.executor: Optional[ProcessPoolExecutor] = None
        self._jobs: dict[str, threading.Event] = {}
        self._lock = threading.Lock()

    def start(self) -> None:
        if self.executor is None:
            self.executor = ProcessPoolExecutor(max_workers=self.max_workers)

    def shutdown(self) -> None:
        with self._lock:
            for ev in self._jobs.values():
                ev.set()
            self._jobs.clear()
        if self.executor is not None:
            self.executor.shutdown(wait=False, cancel_futures=True)
            self.executor = None

    def get_executor(self) -> ProcessPoolExecutor:
        if self.executor is None:
            self.start()
        assert self.executor is not None
        return self.executor

    def register_job(self) -> tuple[str, threading.Event]:
        job_id = uuid.uuid4().hex
        cancel_event = threading.Event()
        with self._lock:
            self._jobs[job_id] = cancel_event
        return job_id, cancel_event

    def cancel_job(self, job_id: str) -> bool:
        with self._lock:
            ev = self._jobs.get(job_id)
            if ev is None:
                return False
            ev.set()
            return True

    def finish_job(self, job_id: str) -> None:
        with self._lock:
            self._jobs.pop(job_id, None)


pool_manager = WorkerPoolManager()