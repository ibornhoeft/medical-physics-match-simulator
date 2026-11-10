# src/version.py

from pathlib import Path
import tomllib


def get_version():

    pyproject = Path(
        "pyproject.toml"
    )

    with open(
        pyproject,
        "rb",
    ) as f:

        data = tomllib.load(f)

    return data["project"]["version"]