"""
run_phd_share_sensitivity.py

Quick sensitivity check varying phd_applicant_rate (0.50 to 0.70) across
key C_max values for the 2027 pool (N=441).
"""

from pathlib import Path
import sys
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.run_publication_experiments import OUTPUT_DIR, aggregate_trials, run_custom_trial
from src.models.config import SimulationConfig
from src.simulation.power import keep_awake


def main(trials: int = 200) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    with keep_awake():
        for phd_rate in (0.50, 0.55, 0.60, 0.65, 0.70):
            for c in (6, 8, 10, 12, 20, 999):
                cfg = SimulationConfig(
                    year=2027,
                    num_applicants=441,
                    phd_applicant_rate=phd_rate,
                    max_interviews_per_applicant=c,
                )
                recs = [run_custom_trial(cfg) for _ in range(trials)]
                rows.append(aggregate_trials(recs, {"phd_rate": phd_rate, "C_max": c}))
            print(f"[PhD-Sens] phd_rate={phd_rate:.2f} complete")

    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_DIR / "phd_share_sensitivity_2027.csv", index=False)
    print(df.pivot(index="C_max", columns="phd_rate", values="fill_rate_mean").to_string())


if __name__ == "__main__":
    main(trials=500)