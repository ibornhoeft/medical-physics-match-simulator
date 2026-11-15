"""
set_year.py

Provides year-aware access
to historical program data.
"""


def get_year_values(
    entry,
    year,
):
    """
    Returns year-specific values.

    Example:
        year = 2027
    """

    return {
        "positions":
            entry.get(
                f"positions_{year}"
            ),

        "match_program":
            entry.get(
                f"match_program_{year}",
                False,
            ),

        "match_code":
            entry.get(
                f"match_code_{year}"
            ),

        "applications_received":
            entry.get(
                f"applications_received_{year}"
            ),
    }