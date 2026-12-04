"""
run_noise_sensitivity.py

Tests whether the critical interview cap transition C* (~8-12) is invariant
under low, baseline, and high screening/ranking noise regimes for 2027 (N=441).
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


def main(trials: int = 500) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    regimes = {
        "low_noise": (0.10, 0.30),
        "baseline_noise": (0.25, 0.65),
        "high_noise": (0.45, 1.00),
    }
    caps = (6, 8, 10, 12, 16, 20, 999)
    rows = []

    with keep_awake():
        for name, (s_scr, s_rnk) in regimes.items():
            for c in caps:
                cfg = SimulationConfig(
                    year=2027,
                    num_applicants=441,
                    max_interviews_per_applicant=c,
                    screening_noise_std=s_scr,
                    ranking_noise_std=s_rnk,
                )
                recs = [run_custom_trial(cfg) for _ in range(trials)]
                rows.append(aggregate_trials(recs, {"noise_regime": name, "C_max": c}))
            print(f"[Noise-Sens] Completed {name}")

    df = pd.DataFrame(rows)
    df.to_csv(OUTPUT_DIR / "noise_sensitivity_2027.csv", index=False)
    print(df.pivot(index="C_max", columns="noise_regime", values="fill_rate_mean").to_string())


if __name__ == "__main__":
    main(trials=200)