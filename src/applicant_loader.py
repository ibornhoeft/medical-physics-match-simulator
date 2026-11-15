"""
applicant_loader.py

Loads applicant-specific ranking
preferences.
"""

import json
from pathlib import Path

APPLICANT_DATABASE = Path(
    "data/applicants/ian_preferences.json"
)


def load_applicant_preferences():
    """
    Returns:

    {
        "ranking": [...]
    }
    """

    with open(
        APPLICANT_DATABASE,
        "r",
        encoding="utf-8",
    ) as f:
        data = json.load(f)

    return {
        "ranking": data[
            "ranking"
        ],
    }