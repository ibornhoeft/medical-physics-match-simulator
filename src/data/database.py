"""
database.py

Deterministic SQLite storage layer with exact trial pooling keyed by canonical program_id.
"""

from collections import Counter
from dataclasses import asdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sqlite3

from src.models.config import SimulationConfig
from src.simulation.version import get_version

DATABASE_FILE = Path("data/database/simulation_results.db")

ACTIVE_CONDITION_OUTCOMES = {"Invited", "Rejected", "Rejected Outright", "Ghosted"}


def get_connection() -> sqlite3.Connection:
    DATABASE_FILE.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DATABASE_FILE, timeout=30.0)


def compute_config_hash(
    config: SimulationConfig,
    preferences: dict,
    personalized: bool = True,
) -> tuple[str, dict]:
    cfg_dict = asdict(config)
    cfg_dict.pop("trials", None)
    raw_overrides = cfg_dict.get("program_weight_overrides", {})
    cfg_dict["program_weight_overrides"] = dict(
        sorted((int(k), float(v)) for k, v in raw_overrides.items())
    )

    cond_enabled = bool(getattr(config, "condition_on_outcomes", True))
    active_outcomes = (
        dict(
            sorted(
                (int(k), str(v))
                for k, v in preferences.get("interview_outcomes", {}).items()
                if str(v) in ACTIVE_CONDITION_OUTCOMES
            )
        )
        if (personalized and cond_enabled)
        else {}
    )

    canonical_payload = {
        "simulator_version": get_version(),
        "personalized": personalized,
        "config": cfg_dict,
        "ranking": [int(x) for x in preferences.get("ranking", [])] if personalized else [],
        "conditioned_outcomes": active_outcomes,
    }
    serialized = json.dumps(canonical_payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest(), canonical_payload


def initialize_database() -> None:
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS simulation_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            simulator_version TEXT NOT NULL,
            config_hash TEXT NOT NULL,
            personalized INTEGER NOT NULL,
            year INTEGER NOT NULL,
            trials INTEGER NOT NULL,
            use_two_factor_strength INTEGER NOT NULL,
            applicant_strength REAL NOT NULL,
            research_strength REAL NOT NULL,
            clinical_strength REAL NOT NULL,
            num_applicants INTEGER NOT NULL,
            avg_applications REAL NOT NULL,
            interviews_per_position REAL NOT NULL,
            program_rank_rate REAL NOT NULL,
            phd_applicant_rate REAL NOT NULL,
            ranking_count INTEGER NOT NULL,
            match_probability REAL NOT NULL,
            avg_interviews REAL NOT NULL,
            avg_matched_rank REAL,
            runtime_seconds REAL NOT NULL,
            matches_count INTEGER NOT NULL,
            total_interviews INTEGER NOT NULL,
            total_matched_rank REAL NOT NULL,
            ranked_matches_count INTEGER NOT NULL,
            interviewed_counts_json TEXT NOT NULL,
            matched_counts_json TEXT NOT NULL,
            matched_ranks_json TEXT NOT NULL,
            full_params_json TEXT NOT NULL
        )
        """
    )
    try:
        conn.execute("CREATE INDEX IF NOT EXISTS idx_simulation_runs_hash ON simulation_runs (config_hash)")
        conn.commit()
    finally:
        conn.close()


def save_simulation_run(config: SimulationConfig, preferences: dict, sim_res: dict) -> str:
    initialize_database()
    personalized = not bool(sim_res.get("calibration_mode", False))
    config_hash, canonical_payload = compute_config_hash(config, preferences, personalized=personalized)

    trials = int(sim_res["trials"])
    matches_count = int(sim_res["matches"])
    total_interviews = int(round(sim_res["average_interviews"] * trials))
    matched_ranks_list = list(sim_res.get("matched_ranks_list", []))
    ranked_matches_count = len(matched_ranks_list)
    total_matched_rank = float(sum(matched_ranks_list))
    avg_matched_rank = total_matched_rank / ranked_matches_count if ranked_matches_count > 0 else None

    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO simulation_runs (
                timestamp, simulator_version, config_hash, personalized, year, trials,
                use_two_factor_strength, applicant_strength, research_strength, clinical_strength,
                num_applicants, avg_applications, interviews_per_position, program_rank_rate,
                phd_applicant_rate, ranking_count, match_probability, avg_interviews,
                avg_matched_rank, runtime_seconds, matches_count, total_interviews,
                total_matched_rank, ranked_matches_count, interviewed_counts_json,
                matched_counts_json, matched_ranks_json, full_params_json
            )
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            (
                datetime.now().isoformat(timespec="seconds"),
                get_version(),
                config_hash,
                1 if personalized else 0,
                int(config.year),
                trials,
                1 if config.use_two_factor_strength else 0,
                float(config.applicant_strength),
                float(config.research_strength),
                float(config.clinical_strength),
                int(config.num_applicants),
                float(config.avg_applications_per_applicant),
                float(config.interviews_per_position),
                float(config.program_rank_rate),
                float(config.phd_applicant_rate),
                len(preferences.get("ranking", [])) if personalized else 0,
                float(sim_res["match_probability"]),
                float(sim_res["average_interviews"]),
                avg_matched_rank,
                float(sim_res.get("runtime", 0.0)),
                matches_count,
                total_interviews,
                total_matched_rank,
                ranked_matches_count,
                json.dumps({str(k): v for k, v in sim_res.get("interviewed_programs", {}).items()}),
                json.dumps({str(k): v for k, v in sim_res.get("matched_programs", {}).items()}),
                json.dumps(matched_ranks_list),
                json.dumps(canonical_payload),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return config_hash


def load_pooled_results(config_hash: str) -> dict | None:
    initialize_database()
    
    conn = get_connection()
    try:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM simulation_runs WHERE config_hash = ? ORDER BY id ASC",
            (config_hash,),
        ).fetchall()
    finally:
        conn.close()

    if not rows:
        return None

    total_trials = sum(int(r["trials"]) for r in rows)
    total_matches = sum(int(r["matches_count"]) for r in rows)
    total_interviews = sum(int(r["total_interviews"]) for r in rows)
    total_matched_rank = sum(float(r["total_matched_rank"]) for r in rows)
    ranked_matches_count = sum(int(r["ranked_matches_count"]) for r in rows)
    total_runtime = sum(float(r["runtime_seconds"]) for r in rows)

    interviewed_counter: Counter[int] = Counter()
    matched_counter: Counter[int] = Counter()
    all_matched_ranks: list[int] = []

    for r in rows:
        interviewed_counter.update({int(k): v for k, v in json.loads(r["interviewed_counts_json"]).items()})
        matched_counter.update({int(k): v for k, v in json.loads(r["matched_counts_json"]).items()})
        all_matched_ranks.extend(json.loads(r["matched_ranks_json"]))

    latest = rows[-1]
    return {
        "pooled_run_count": len(rows),
        "config_hash": config_hash,
        "trials": total_trials,
        "year": int(latest["year"]),
        "strength": float(latest["applicant_strength"]),
        "matches": total_matches,
        "match_probability": total_matches / total_trials if total_trials > 0 else 0.0,
        "average_interviews": total_interviews / total_trials if total_trials > 0 else 0.0,
        "average_matched_rank": total_matched_rank / ranked_matches_count if ranked_matches_count > 0 else None,
        "matched_programs": dict(matched_counter),
        "interviewed_programs": dict(interviewed_counter),
        "matched_ranks_list": all_matched_ranks,
        "runtime": total_runtime,
        "calibration_mode": not bool(latest["personalized"]),
    }