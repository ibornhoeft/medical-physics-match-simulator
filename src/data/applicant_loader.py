"""
applicant_loader.py

Loads applicant-specific ranking preferences using canonical integer program_id keys,
auto-generating a randomized starter user_preferences.json if none exists.
"""

import json
from pathlib import Path
import random
from src.data.program_loader import load_programs
from src.data.program_repository import get_name_to_id_map

DEFAULT_USER_PREFERENCES_PATH = Path("data/applicants/user_preferences.json")
SAMPLE_PREFERENCES_PATH = DEFAULT_USER_PREFERENCES_PATH
LOCAL_PREFERENCE_CANDIDATES = [
    DEFAULT_USER_PREFERENCES_PATH,
    Path("data/applicants/ian_preferences.json"),
]

def generate_random_starter_preferences(target_path: Path = DEFAULT_USER_PREFERENCES_PATH, count: int = 12) -> Path:
    programs_2027 = list(load_programs(year=2027, match_only=True).values())
    non_phd = [p.program_id for p in programs_2027 if not getattr(p, "phd_required", False)]
    pool = non_phd if len(non_phd) >= count else [p.program_id for p in programs_2027]
    picked = random.sample(pool, min(count, len(pool)))
    starter = {
        "name": "Applicant", "ranking": picked,
        "tier1_cutoff": min(8, len(picked)), "tier2_cutoff": min(10, len(picked)),
        "interested_programs": list(picked), "applied_programs": list(picked),
        "program_statuses": {str(pid): "Applied" for pid in picked},
        "interview_outcomes": {}, "program_weight_overrides": {},
        "whatif_ranking": list(picked), "whatif_t1": min(8, len(picked)), "whatif_t2": min(10, len(picked)),
        "app_settings": {},
    }
    target_path.parent.mkdir(parents=True, exist_ok=True)
    with open(target_path, "w", encoding="utf-8") as f:
        json.dump(starter, f, indent=4)
    return target_path

def resolve_preferences_path() -> Path:
    for candidate in LOCAL_PREFERENCE_CANDIDATES:
        if candidate.exists():
            return candidate
    return generate_random_starter_preferences(DEFAULT_USER_PREFERENCES_PATH)

def _to_id_list(items: list, name_to_id: dict[str, int]) -> list[int]:
    out: list[int] = []
    for item in items:
        if isinstance(item, int):
            out.append(item)
        elif isinstance(item, str):
            if item.isdigit():
                out.append(int(item))
            elif item in name_to_id:
                out.append(name_to_id[item])
    return out

def _to_id_dict(mapping: dict, name_to_id: dict[str, int]) -> dict[int, object]:
    out: dict[int, object] = {}
    for k, v in mapping.items():
        if isinstance(k, int):
            out[k] = v
        elif isinstance(k, str):
            if k.isdigit():
                out[int(k)] = v
            elif k in name_to_id:
                out[name_to_id[k]] = v
    return out

def normalize_preferences_dict(data: dict) -> dict:
    name_to_id = get_name_to_id_map()
    ranking = _to_id_list(data.get("ranking", []), name_to_id)
    t1, t2 = int(data.get("tier1_cutoff", 15)), int(data.get("tier2_cutoff", 20))
    wi_raw = data.get("whatif_ranking")
    wi_ranking = _to_id_list(wi_raw, name_to_id) if wi_raw is not None else list(ranking)
    return {
        "name": data.get("name", "Applicant"), "ranking": ranking,
        "tier1_cutoff": t1, "tier2_cutoff": t2,
        "interested_programs": _to_id_list(data.get("interested_programs", ranking), name_to_id),
        "applied_programs": _to_id_list(data.get("applied_programs", []), name_to_id),
        "program_statuses": _to_id_dict(data.get("program_statuses", {}), name_to_id),
        "interview_outcomes": _to_id_dict(data.get("interview_outcomes", {}), name_to_id),
        "program_weight_overrides": {pid: float(w) for pid, w in _to_id_dict(data.get("program_weight_overrides", {}), name_to_id).items()},
        "whatif_ranking": wi_ranking, "whatif_t1": int(data.get("whatif_t1", t1)), "whatif_t2": int(data.get("whatif_t2", t2)),
        "app_settings": dict(data.get("app_settings", {})),
    }

def load_applicant_preferences(path: Path | None = None) -> dict:
    target_path = path or resolve_preferences_path()
    with open(target_path, "r", encoding="utf-8") as f:
        return normalize_preferences_dict(json.load(f))