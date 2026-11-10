"""
program_repository.py

Utilities for loading program data.
"""

import json
from pathlib import Path

import pandas as pd


PROGRAM_FILE = (
    Path(
        "data/programs/programs.json"
    )
)


def load_programs_json():

    with open(
        PROGRAM_FILE,
        "r",
        encoding="utf-8",
    ) as f:

        return json.load(f)


def load_programs_dataframe():

    return pd.DataFrame(
        load_programs_json()
    )


def get_program_names():

    df = load_programs_dataframe()

    return sorted(
        df["program_name"]
        .dropna()
        .tolist()
    )