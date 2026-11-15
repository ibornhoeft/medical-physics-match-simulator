"""
build_program_database.py

Reads:

    Medical_Physics_Residency_Tracker_Expanded_CityState.xlsx

and creates:

    data/programs/programs.json

Only stores raw program information.

No desirability calculations are performed here.
"""

from pathlib import Path
import json
import math

import pandas as pd


INPUT_FILE = (
    "data/raw/Medical_Physics_Residency_Tracker_Expanded_CityState.xlsx"
)

OUTPUT_FILE = (
    "data/programs/programs.json"
)

def parse_positions(value):
    """
    Preserve uncertain information.

    Examples:

    2         -> positions_this_year=2

    1-2       -> positions_this_year=None
                 positions_raw="1-2"

    3 total   -> positions_this_year=None
                 positions_raw="3 total"

    blank     -> positions_this_year=None
    """

    if pd.isna(value):

        return {
            "positions_this_year": None,
            "positions_raw": None,
        }

    text = str(value).strip()

    try:

        numeric = int(text)

        return {
            "positions_this_year": numeric,
            "positions_raw": None,
        }

    except ValueError:

        return {
            "positions_this_year": None,
            "positions_raw": text,
        }

def clean_integer(value):

    if pd.isna(value):
        return None

    try:
        return int(value)

    except (ValueError, TypeError):
        return None

def clean_match_year(value):

    if pd.isna(value):
        return {
            "match_program": False,
            "match_code": None,
        }

    value = str(value).strip()

    if value.lower() == "no":
        return {
            "match_program": False,
            "match_code": None,
        }

    return {
        "match_program": True,
        "match_code": value,
    }

def main():

    input_path = Path(INPUT_FILE)

    if not input_path.exists():

        raise FileNotFoundError(
            f"Workbook not found: {input_path}"
        )   

    print()
    print("Loading workbook...")
    print()

    df = pd.read_excel(
        INPUT_FILE,
        sheet_name="Residency Programs",
        engine="openpyxl",
    )

    programs = []

    for _, row in df.iterrows():

        program_name = row.get(
            "Program Name"
        )

        if pd.isna(program_name):
            continue

        track = row.get(
            "Track"
        )

        prestige = row.get(
            "Prestige (1-5)"
        )

        research = row.get(
            "Research Activity (1-5)"
        )

        positions = parse_positions(
            row.get(
                "Positions This Year"
            )
        )

        match_info = clean_match_year(
            row.get(
                "Match?"
            )
        )

        historical_data = {}

        for year in range(2020, 2028):

            historical_data[
                f"positions_{year}"
            ] = clean_integer(
                row.get(
                    f"Positions in {year}"
                )
            )

            historical_data[
                f"applications_received_{year}"
            ] = clean_integer(
                row.get(
                    f"Applications Received in {year}"
                )
            )

            match_info = clean_match_year(
                row.get(
                    f"Match {year}"
                )
            )

            historical_data[
                f"match_program_{year}"
            ] = match_info[
                "match_program"
            ]

            historical_data[
                f"match_code_{year}"
            ] = match_info[
                "match_code"
            ]

        program = {

            "program_name": str(
                program_name
            ).strip(),

            "track": (
                None
                if pd.isna(track)
                else str(track).strip()
            ),

            "prestige": (
                None
                if pd.isna(prestige)
                else int(prestige)
            ),

            "research_activity": (
                None
                if pd.isna(research)
                else int(research)
            ),

            **historical_data,

            **match_info,

            **positions,
        }

        programs.append(
            program
        )

    output_path = Path(
        OUTPUT_FILE
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with open(
        output_path,
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(
            programs,
            f,
            indent=4,
            ensure_ascii=False,
        )

    print(
        f"Programs written: "
        f"{len(programs)}"
    )

    print(
        f"Output: {output_path}"
    )

    print()


if __name__ == "__main__":
    main()