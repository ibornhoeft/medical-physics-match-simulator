"""
ranking_results.py

Utilities for saving ranking simulation
results.
"""

from src.data.database import (
    insert_ranking_result,
)


def save_ranking_simulation(
    timestamp,
    strength,
    match_probability,
    avg_interviews,
    trials,
    matched_programs,
):
    """
    Save ranking simulation
    to SQLite.
    """

    for (
        program,
        count,
    ) in matched_programs.items():

        frequency = (
            count / trials
        )

        insert_ranking_result(

            timestamp,

            strength,

            match_probability,

            avg_interviews,

            trials,

            program,

            frequency,
        )