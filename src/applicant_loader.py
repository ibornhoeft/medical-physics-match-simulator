"""
applicant_loader.py

Loads applicant-specific application and
ranking preferences.
"""

import json

from pathlib import Path


APPLICANT_DATABASE = (
    Path("data/applicants/ian_preferences.json")
)


def load_applicant_preferences():
    """
    Load Ian's applications and ranking.

    Returns:

    {
        "applications": [...],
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
        "applications": data[
            "applications"
        ],

        "ranking": data[
            "ranking"
        ],
    }