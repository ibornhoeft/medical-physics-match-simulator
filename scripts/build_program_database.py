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
import sys
import json
import math

import pandas as pd

from statistics import (
    mean,
    pstdev,
)

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.data.geocoder import geocode_missing_programs

INPUT_FILE = (
    "data/raw/Medical_Physics_Residency_Tracker_Expanded_CityState.xlsx"
)

MATCH_STATISTICS_FILE = (
    "data/match_statistics/match_statistics.json"
)

OUTPUT_FILE = (
    "data/programs/programs.json"
)

HISTORICAL_GROUPS = {
    "duke_therapy": [
        "Duke University Medical Center (Therapy) (2 years)",
        "Duke University Medical Center (Therapy) (4 years)",
    ],

    "penn_therapy": [
        "University of Pennsylvania (Therapy) 2 years",
        "University of Pennsylvania (Therapy) 3 years",
    ],

    "bc_cancer": [
        "BC Cancer- Vancouver",
        "BC Cancer- Surrey",
        "BC Cancer- Victoria",
        "BC Cancer- Abbotsford",
        "BC Cancer- Kelowna",
        "BC Cancer- Prince George",
    ],

    "texas_oncology": [
        "Texas Oncology- Austin",
        "Texas Oncology- Dallas",
        "Texas Oncology- Ft. Worth",
        "Texas Oncology- Houston",
        "Texas Oncology- North Dallas",
    ],

    "mary_bird": [
        "Mary Bird Perkins Cancer Center",
        "University of Mississippi",
        "Willis Knighton Cancer Center",
    ],

    "wake_forest": [
        "Atrium Health Wake Forest Baptist- Charlotte Region",
        "Atrium Health Wake Forest Baptist- Winston-Salem Region",
    ],

    "toronto": [
        "University of Toronto- Princess Margaret Cancer Centre",
        "University of Toronto- Sunnybrook-Odette Cancer Centre",
    ],

    # "uc_davis": [
    #     "University of California Davis- UC Davis Health",
    #     "University of California Davis- Sutter Health",
    # ],

    "varian": [
        "City of Hope-Atlanta",
        "City of Hope-Chicago",
        "City of Hope-Phoenix",
        "Memorial Hermann Health System",
        "Missouri Baptist Medical Center",
    ],

    "thomas_jefferson": [
        "Thomas Jefferson University Hospital- Christiana Affiliate Residency",
        "Thomas Jefferson University Hospital- Jefferson Asplundh",
        "Thomas Jefferson University Hospital- Jefferson City",
        "Thomas Jefferson University Hospital- Jefferson Lehigh",
    ],
}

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

def clean_boolean_yn(value):
    """
    Convert spreadsheet Y/N values
    into booleans.
    """

    if value is None:
        return False

    if pd.isna(value):
        return False

    return (
        str(value)
        .strip()
        .upper()
        == "Y"
    )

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

def compute_historical_metrics(
    historical_data,
    match_statistics,
):
    ratios = []

    for year in range(
        2020,
        2027,
    ):

        applications = (
            historical_data.get(
                f"applications_received_{year}"
            )
        )

        participated = (
            historical_data.get(
                f"match_program_{year}"
            )
        )

        applicants = (
            match_statistics
            .get(
                str(year),
                {},
            )
            .get(
                "participating_applicants"
            )
        )

        positions = (
            historical_data.get(
                f"positions_{year}"
            )
        )

        match_code = (
            historical_data.get(
                f"match_code_{year}"
            )
        )

        if (
            applications is None
            or applicants is None
            or positions is None
            or match_code is None
        ):
            continue

        # Exclude placeholder/withdrawn years (e.g., 1 application or 0 positions)
        if applications <= 5 or positions <= 0:
            continue

        ratios.append(
            applications
            / applicants
        )

    if not ratios:

        return {
            "historical_applicant_ratio_mean":
                None,

            "historical_applicant_ratio_std":
                None,

            "historical_sample_size":
                0,
        }

    return {
        "historical_applicant_ratio_mean":
            mean(ratios),

        "historical_applicant_ratio_std":
            (
                pstdev(ratios)
                if len(ratios) > 1
                else 0
            ),

        "historical_sample_size":
            len(ratios),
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

    with open(
        MATCH_STATISTICS_FILE,
        "r",
        encoding="utf-8",
    ) as f:

        match_statistics = (
            json.load(f)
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

        city = row.get("City")
        state = row.get("State") if "State" in df.columns else row.get("State/Province")

        positions = parse_positions(
            row.get(
                "Positions This Year"
            )
        )

        # match_info = clean_match_year(
        #     row.get(
        #         "Match?"
        #     )
        # )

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

            year_match_info = clean_match_year(
                row.get(
                    f"Match {year}"
                )
            )

            historical_data[
                f"match_code_{year}"
            ] = year_match_info[
                "match_code"
            ]

            historical_data[
                f"phd_{year}"
            ] = clean_boolean_yn(
                row.get(
                    f"PhD {year}"
                )
            )

        historical_metrics = (
            compute_historical_metrics(
                historical_data,
                match_statistics,
            )
        )

        sample_size = (
            historical_metrics[
                "historical_sample_size"
            ]
        )

        if sample_size >= 5:

            historical_metrics[
                "historical_reliability"
            ] = "High"

        elif sample_size >= 3:

            historical_metrics[
                "historical_reliability"
            ] = "Medium"

        elif sample_size >= 1:

            historical_metrics[
                "historical_reliability"
            ] = "Low"

        else:

            historical_metrics[
                "historical_reliability"
            ] = "Missing"

        historical_group = None

        for (
            group_name,
            members,
        ) in HISTORICAL_GROUPS.items():

            if program_name in members:

                historical_group = (
                    group_name
                )

                break

        program = {

            "program_name": str(
                program_name
            ).strip(),

            "track": (
                None
                if pd.isna(track)
                else str(track).strip()
            ),

            "city": None if pd.isna(city) else str(city).strip(),
            "state": None if pd.isna(state) else str(state).strip(),

            "historical_desirability_std": None,

            "historical_group":
                historical_group,

            **historical_metrics,

            **historical_data,

            # **match_info,

            **positions,
        }

        programs.append(
            program
        )

    all_ratios = [
        p[
            "historical_applicant_ratio_mean"
        ]
        for p in programs
        if p[
            "historical_applicant_ratio_mean"
        ]
        is not None
    ]

    max_ratio = (
        max(all_ratios)
        if all_ratios
        else 1.0
    )

    for program in programs:

        ratio = program.get(
            "historical_applicant_ratio_mean"
        )

        if ratio is None:

            program[
                "historical_desirability"
            ] = None

        else:

            program[
                "historical_desirability"
            ] = (
                ratio
                / max_ratio
            )

    ratio_mean = program.get("historical_applicant_ratio_mean")
    ratio_std = program.get("historical_applicant_ratio_std")

    if ratio_mean is not None and max_ratio > 0:
        program["historical_desirability"] = ratio_mean / max_ratio
    else:
        program["historical_desirability"] = None

    if ratio_std is not None and ratio_std > 0 and max_ratio > 0:
        program["historical_desirability_std"] = ratio_std / max_ratio
    else:
        program["historical_desirability_std"] = None

    groups = {}

    for program in programs:

        group = program.get(
            "historical_group"
        )

        if group is None:
            continue

        groups.setdefault(
            group,
            [],
        ).append(
            program
        )

    for (
        group_name,
        members,
    ) in groups.items():

        group_score = max(
            (
                p.get("historical_desirability")
                or 0
            )
            for p in members
        )

        group_std = max(
            (
                p.get("historical_desirability_std")
                or 0
            )
            for p in members
        )

        active_members = [
            p for p in members
            if (p.get("positions_2027") or 0) > 0
        ]

        if not active_members:
            continue

        site_scale = 1.0 / (len(active_members) ** 0.35)

        for program in members:
            positions = program.get("positions_2027") or 0

            if positions > 0:
                program["historical_desirability"] = (
                    group_score * site_scale
                )
                program["historical_desirability_std"] = (
                    group_std * site_scale
                    if group_std > 0
                    else None
                )
            else:
                program["historical_desirability"] = 0.0
                program["historical_desirability_std"] = None

    output_path = Path(
        OUTPUT_FILE
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    existing_ids = {}
    if output_path.exists():
        with open(output_path, "r", encoding="utf-8") as f:
            for old_p in json.load(f):
                if old_p.get("program_id") is not None:
                    existing_ids[old_p["program_name"]] = int(old_p["program_id"])

    next_id = (max(existing_ids.values()) + 1) if existing_ids else 0
    for program in programs:
        name = program["program_name"]
        if name in existing_ids:
            program["program_id"] = existing_ids[name]
        else:
            program["program_id"] = next_id
            next_id += 1

    existing_coords = {}
    if output_path.exists():
        with open(output_path, "r", encoding="utf-8") as f:
            for old_p in json.load(f):
                if old_p.get("latitude") is not None and old_p.get("longitude") is not None:
                    existing_coords[old_p["program_name"]] = (
                        old_p["latitude"],
                        old_p["longitude"],
                    )

    for program in programs:
        coords = existing_coords.get(program["program_name"])
        program["latitude"] = coords[0] if coords else None
        program["longitude"] = coords[1] if coords else None

    newly_geocoded = geocode_missing_programs(programs)
    print(f"Newly geocoded programs: {newly_geocoded}")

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