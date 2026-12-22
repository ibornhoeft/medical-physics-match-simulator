# src/version.py

from functools import lru_cache
from pathlib import Path
import tomllib


@lru_cache(maxsize=1)
def get_version() -> str:
    pyproject = Path(__file__).resolve().parents[2] / "pyproject.toml"
    with open(pyproject, "rb") as f:
        data = tomllib.load(f)
    return data["project"]["version"]