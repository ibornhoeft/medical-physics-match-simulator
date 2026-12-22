"""
id_utils.py

Shared canonical program_id normalization utilities for simulation views and maps.
"""

from src.data.program_repository import get_name_to_id_map


def normalize_id_counts(raw: dict) -> dict[int, int]:
    name_to_id = get_name_to_id_map()
    out: dict[int, int] = {}
    for k, v in raw.items():
        if isinstance(k, int):
            out[k] = out.get(k, 0) + int(v)
        elif isinstance(k, str) and k.isdigit():
            out[int(k)] = out.get(int(k), 0) + int(v)
        elif k in name_to_id:
            out[name_to_id[k]] = out.get(name_to_id[k], 0) + int(v)
    return out