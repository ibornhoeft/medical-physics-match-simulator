from pathlib import Path
import csv
import time

from collections import Counter

from src.models.config import (
    SimulationConfig,
)

from src.data.applicant_loader import (
    load_applicant_preferences,
)

from src.simulation.simulation import (
    run_single_simulation,
)

from src.data.database import (
    initialize_database,
    insert_ranking_result,
)

from src.simulation.power import (
    prevent_sleep,
    allow_sleep,
)

from src.output.ranking_results import (
    save_ranking_simulation,
)

def main():

    prevent_sleep()

    try:

        initialize_database()

        timestamp = time.strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        preferences = (
            load_applicant_preferences()
        )

        strengths = [
            0.60,
            0.65,
            0.70,
            0.75,
            0.80,
        ]

        run_id = time.strftime(
            "%Y%m%d_%H%M%S"
        )

        output_file = (
            Path(
                "data/outputs/ranking_simulations"
            )
            / f"{run_id}_strength_sweep_results.csv"
        )

        output_file.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        with open(
            output_file,
            "w",
            newline="",
        ) as csvfile:

            writer = csv.writer(
                csvfile
            )

            writer.writerow(
                [
                    "strength",
                    "match_probability",
                    "avg_interviews",
                    "program",
                    "frequency",
                ]
            )

            for strength in strengths:

                strength_start = time.perf_counter()

                config = SimulationConfig()

                config.applicant_strength = strength

                config.trials = 10000

                trials = config.trials

                matches = 0

                total_interviews = 0

                matched_programs = Counter()

                for _ in range(trials):

                    result = run_single_simulation(
                        config,
                        preferences=preferences,
                        personalized=True,
                    )

                    total_interviews += (
                        result["interviews"]
                    )

                    if result["matched"]:

                        matches += 1

                        if (
                            result["matched_program"]
                            is not None
                        ):

                            matched_programs[
                                result["matched_program"]
                            ] += 1

                print()

                print("=" * 60)

                print(
                    f"STRENGTH = {strength:.2f}"
                )

                print("=" * 60)

                print()

                print(
                    f"Match Probability: "
                    f"{matches / trials:.4f}"
                )

                print(
                    f"Average Interviews: "
                    f"{total_interviews / trials:.2f}"
                )

                print()

                print(
                    "Top Match Destinations"
                )

                print()

                save_ranking_simulation(
                    timestamp,
                    strength,
                    matches / trials,
                    total_interviews / trials,
                    trials,
                    matched_programs,
                )

                print(
                    f"{program:<60}"
                    f"{count / trials:.4f}"
                )

                print()

                for (
                    program,
                    count,
                ) in matched_programs.most_common():

                    writer.writerow(
                        [
                            strength,
                            matches / trials,
                            total_interviews / trials,
                            program,
                            count / trials,
                        ]
                    )

                elapsed = (
                    time.perf_counter()
                    - strength_start
                )

                print(
                    f"Elapsed: {elapsed:.1f} seconds"
                )

    finally:

        allow_sleep()


if __name__ == "__main__":

    main()