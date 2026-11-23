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

    match_code = entry.get(
        f"match_code_{year}"
    )

    return {
        "positions":
            entry.get(
                f"positions_{year}"
            ),

        "match_program":
            match_code is not None,

        "match_code":
            match_code,

        "applications_received":
            entry.get(
                f"applications_received_{year}"
            ),
    }