"""
applicant_loader.py

Loads applicant-specific ranking preferences from local private storage
(data/applicants/) with automatic fallback to the anonymized public
example profile (data/examples/sample_preferences.json).
"""

import json
from pathlib import Path

LOCAL_PREFERENCE_CANDIDATES = [
    Path("data/applicants/user_preferences.json"),
    Path("data/applicants/ian_preferences.json"),
]
SAMPLE_PREFERENCES_PATH = Path("data/examples/sample_preferences.json")


def resolve_preferences_path() -> Path:
    """Returns the first available local preference file, or the public example."""
    for candidate in LOCAL_PREFERENCE_CANDIDATES:
        if candidate.exists():
            return candidate
    return SAMPLE_PREFERENCES_PATH


def load_applicant_preferences(path: Path | None = None) -> dict:
    """
    Loads applicant preferences and optional cutoffs/outcomes/overrides.
    """
    target_path = path or resolve_preferences_path()
    with open(target_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return {
        "name": data.get("name", "Applicant"),
        "ranking": list(data.get("ranking", [])),
        "tier1_cutoff": data.get("tier1_cutoff", 15),
        "tier2_cutoff": data.get("tier2_cutoff", 35),
        "interested_programs": list(data.get("interested_programs", [])),
        "applied_programs": list(data.get("applied_programs", [])),
        "interview_outcomes": dict(data.get("interview_outcomes", {})),
        "program_weight_overrides": dict(data.get("program_weight_overrides", {})),
    }