"""CLI wrapper to geocode missing North American program coordinates."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data.geocoder import geocode_missing_programs

PATH = Path("data/programs/programs.json")
if __name__ == "__main__":
    programs = json.loads(PATH.read_text(encoding="utf-8"))
    count = geocode_missing_programs(programs)
    PATH.write_text(json.dumps(programs, indent=4, ensure_ascii=False), encoding="utf-8")
    print(f"Newly geocoded: {count}")
