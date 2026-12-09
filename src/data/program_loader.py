"""
program_loader.py

Loads residency programs from data/programs/programs.json with in-memory JSON caching.
"""

import json
from pathlib import Path
from src.data.set_year import get_year_values
from src.models.config import SimulationConfig
from src.models.program import Program

PROGRAM_DATABASE = Path("data/programs/programs.json")
_RAW_DATA_CACHE: list[dict] | None = None


def _get_raw_program_data() -> list[dict]:
    global _RAW_DATA_CACHE
    if _RAW_DATA_CACHE is None:
        with open(PROGRAM_DATABASE, "r", encoding="utf-8") as f:
            _RAW_DATA_CACHE = json.load(f)
    return _RAW_DATA_CACHE


def determine_positions(entry: dict, year: int) -> int:
    values = get_year_values(entry, year)
    positions, match_code = values["positions"], values["match_code"]
    if positions is not None:
        return int(positions)
    if match_code is not None:
        fallback_pos = entry.get("positions_2027")
        return int(fallback_pos) if (fallback_pos is not None and int(fallback_pos) > 0) else 1
    return 0


def load_programs(
    year: int = 2027,
    match_only: bool | None = None,
    default_desirability_std: float | None = None,
    config: SimulationConfig | None = None,
) -> dict[int, Program]:
    cfg = config or SimulationConfig()
    if match_only is None:
        match_only = cfg.match_only
    if default_desirability_std is None:
        default_desirability_std = cfg.default_desirability_std

    programs: dict[int, Program] = {}
    program_id = 0
    for entry in _get_raw_program_data():
        year_match_code = entry.get(f"match_code_{year}")
        if match_only and year_match_code is None:
            continue
        positions = determine_positions(entry, year)
        if positions == 0:
            continue

        desirability = entry.get("historical_desirability")
        if desirability is None:
            desirability = cfg.new_imaging_desirability if entry.get("track") == "Imaging" else cfg.new_therapy_desirability

        program = Program(id=program_id, desirability=desirability, positions=positions)
        program.program_id = int(entry["program_id"]) if entry.get("program_id") is not None else program_id
        program.name = entry["program_name"]
        program.track = entry["track"]
        program.match_program = year_match_code is not None
        program.match_code = year_match_code
        program.phd_required = entry.get(f"phd_{year}", False)
        program.historical_group = entry.get("historical_group")
        for y in range(2020, 2028):
            setattr(program, f"positions_{y}", entry.get(f"positions_{y}"))
            setattr(program, f"applications_received_{y}", entry.get(f"applications_received_{y}"))
            setattr(program, f"match_code_{y}", entry.get(f"match_code_{y}"))
            setattr(program, f"phd_{y}", entry.get(f"phd_{y}", False))

        program.positions_raw = entry.get("positions_raw")
        program.historical_desirability = entry.get("historical_desirability")
        program.historical_sample_size = entry.get("historical_sample_size", 0)
        program.historical_reliability = entry.get("historical_reliability", "Missing")
        d_std = entry.get("historical_desirability_std")
        program.desirability_std = d_std if (d_std is not None and d_std > 0) else default_desirability_std

        programs[program_id] = program
        program_id += 1
    return programs