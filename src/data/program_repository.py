"""
program_repository.py

Utilities for loading program data and resolving canonical program IDs.
"""

from functools import lru_cache
import json
from pathlib import Path
import pandas as pd

PROGRAM_FILE = Path("data/programs/programs.json")


def load_programs_json() -> list[dict]:
    with open(PROGRAM_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_programs_dataframe() -> pd.DataFrame:
    return pd.DataFrame(load_programs_json())


@lru_cache(maxsize=1)
def get_id_to_name_map() -> dict[int, str]:
    mapping: dict[int, str] = {}
    for idx, entry in enumerate(load_programs_json()):
        pid = int(entry["program_id"]) if entry.get("program_id") is not None else idx
        mapping[pid] = entry["program_name"]
    return mapping


@lru_cache(maxsize=1)
def get_name_to_id_map() -> dict[str, int]:
    return {name: pid for pid, name in get_id_to_name_map().items()}


def get_program_name(program_id: int | str) -> str:
    try:
        pid = int(program_id)
    except (ValueError, TypeError):
        return str(program_id)
    return get_id_to_name_map().get(pid, f"Program #{pid}")


def get_program_names() -> list[str]:
    return sorted(get_id_to_name_map().values())