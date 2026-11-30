"""
database.py

Deterministic SQLite storage layer with exact trial pooling for matching parameter sets.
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


def get_connection() -> sqlite3.Connection:
    DATABASE_FILE.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DATABASE_FILE)


def compute_config_hash(
    config: SimulationConfig,
    preferences: dict,
    personalized: bool = True,
) -> tuple[str, dict]:
    """
    Produces a deterministic SHA-256 hash and canonical payload of all parameters
    that govern simulation outcomes so identical runs can be pooled accurately.
    """
    cfg_dict = asdict(config)
    # Exclude trial count so a 500-trial run and a 2,000-trial run share the same hash
    cfg_dict.pop("trials", None)
    # Sort overrides dictionary for deterministic serialization
    cfg_dict["program_weight_overrides"] = dict(
        sorted(cfg_dict.get("program_weight_overrides", {}).items())
    )

    canonical_payload = {
        "simulator_version": get_version(),
        "personalized": personalized,
        "config": cfg_dict,
        "ranking": list(preferences.get("ranking", [])) if personalized else [],
    }

    serialized = json.dumps(canonical_payload, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(serialized.encode("utf-8")).hexdigest()
    return digest, canonical_payload


def initialize_database() -> None:
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS simulation_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            simulator_version TEXT NOT NULL,
            config_hash TEXT NOT NULL,
            personalized INTEGER NOT NULL,
            year INTEGER NOT NULL,
            trials INTEGER NOT NULL,

            -- Key applicant & model parameters (easy SQL querying)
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

            -- Summary metrics
            match_probability REAL NOT NULL,
            avg_interviews REAL NOT NULL,
            avg_matched_rank REAL,
            runtime_seconds REAL NOT NULL,

            -- Exact raw counts for lossless trial pooling
            matches_count INTEGER NOT NULL,
            total_interviews INTEGER NOT NULL,
            total_matched_rank REAL NOT NULL,
            ranked_matches_count INTEGER NOT NULL,
            interviewed_counts_json TEXT NOT NULL,
            matched_counts_json TEXT NOT NULL,
            matched_ranks_json TEXT NOT NULL,

            -- Full deterministic parameter snapshot
            full_params_json TEXT NOT NULL
        )
        """
    )

    cursor.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_simulation_runs_hash
        ON simulation_runs (config_hash)
        """
    )

    conn.commit()
    conn.close()


def save_simulation_run(
    config: SimulationConfig,
    preferences: dict,
    sim_res: dict,
) -> str:
    """
    Persists a completed simulation run with exact raw counts and full deterministic metadata.
    Returns the config_hash for this parameter set.
    """
    initialize_database()
    personalized = not bool(sim_res.get("calibration_mode", False))
    config_hash, canonical_payload = compute_config_hash(
        config=config,
        preferences=preferences,
        personalized=personalized,
    )

    trials = int(sim_res["trials"])
    matches_count = int(sim_res["matches"])
    total_interviews = int(round(sim_res["average_interviews"] * trials))
    matched_ranks_list = list(sim_res.get("matched_ranks_list", []))
    ranked_matches_count = len(matched_ranks_list)
    total_matched_rank = float(sum(matched_ranks_list))
    avg_matched_rank = (
        total_matched_rank / ranked_matches_count
        if ranked_matches_count > 0
        else None
    )

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO simulation_runs (
            timestamp,
            simulator_version,
            config_hash,
            personalized,
            year,
            trials,
            use_two_factor_strength,
            applicant_strength,
            research_strength,
            clinical_strength,
            num_applicants,
            avg_applications,
            interviews_per_position,
            program_rank_rate,
            phd_applicant_rate,
            ranking_count,
            match_probability,
            avg_interviews,
            avg_matched_rank,
            runtime_seconds,
            matches_count,
            total_interviews,
            total_matched_rank,
            ranked_matches_count,
            interviewed_counts_json,
            matched_counts_json,
            matched_ranks_json,
            full_params_json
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
            json.dumps(sim_res.get("interviewed_programs", {})),
            json.dumps(sim_res.get("matched_programs", {})),
            json.dumps(matched_ranks_list),
            json.dumps(canonical_payload),
        ),
    )
    conn.commit()
    conn.close()
    return config_hash


def load_pooled_results(config_hash: str) -> dict | None:
    """
    Combines all stored simulation runs matching `config_hash` into a single
    high-precision aggregate result dictionary.
    """
    initialize_database()
    conn = get_connection()
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    rows = cursor.execute(
        """
        SELECT *
        FROM simulation_runs
        WHERE config_hash = ?
        ORDER BY id ASC
        """,
        (config_hash,),
    ).fetchall()
    conn.close()

    if not rows:
        return None

    total_trials = 0
    total_matches = 0
    total_interviews = 0
    total_matched_rank = 0.0
    ranked_matches_count = 0
    interviewed_counter = Counter()
    matched_counter = Counter()
    all_matched_ranks = []
    total_runtime = 0.0

    for row in rows:
        total_trials += int(row["trials"])
        total_matches += int(row["matches_count"])
        total_interviews += int(row["total_interviews"])
        total_matched_rank += float(row["total_matched_rank"])
        ranked_matches_count += int(row["ranked_matches_count"])
        total_runtime += float(row["runtime_seconds"])

        interviewed_counter.update(json.loads(row["interviewed_counts_json"]))
        matched_counter.update(json.loads(row["matched_counts_json"]))
        all_matched_ranks.extend(json.loads(row["matched_ranks_json"]))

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
        "average_matched_rank": (
            total_matched_rank / ranked_matches_count
            if ranked_matches_count > 0
            else None
        ),
        "matched_programs": dict(matched_counter),
        "interviewed_programs": dict(interviewed_counter),
        "matched_ranks_list": all_matched_ranks,
        "runtime": total_runtime,
        "calibration_mode": not bool(latest["personalized"]),
    }