"""
generate_heatmap.py

Generates a heat map showing:

Applicant Strength
        vs
Applications Submitted
        vs
Match Probability

and saves both the image and CSV
for later analysis.
"""

from pathlib import Path

import csv
import time

import matplotlib.pyplot as plt
import numpy as np

from src.models.config import (
    SimulationConfig,
    SIMULATOR_VERSION,
)

from src.analysis.statistics import run_trials

from src.simulation.power import (
    prevent_sleep,
    allow_sleep,
)

from src.experiments import (
    generate_heatmap_data,
)

from src.output.results import (
    save_metadata_csv,
    generate_run_id,
    get_experiment_dir,
)

from src.aggregate import (
    append_heatmap_results,
    append_threshold_table,
    append_metadata,
)

def applications_needed_table(
    strengths,
    heatmap,
    application_counts,
    run_name,
    experiment_name,
):
    """
    Generate and save a table showing the
    number of applications required to
    exceed various match probability
    thresholds.
    """

    import csv
    from pathlib import Path

    thresholds = [
        0.50,
        0.75,
        0.90,
        0.95,
        0.99,
    ]

    rows = []

    print()
    print("=" * 80)
    print("APPLICATIONS REQUIRED")
    print("=" * 80)
    print()

    header = (
        f"{'Strength':<10}"
        f"{'50%':>8}"
        f"{'75%':>8}"
        f"{'90%':>8}"
        f"{'95%':>8}"
        f"{'99%':>8}"
    )

    print(header)
    print("-" * len(header))

    for row_idx, strength in enumerate(
        strengths
    ):

        probabilities = heatmap[
            row_idx
        ]

        row = [
            f"{strength:.2f}"
        ]

        csv_row = [
            float(strength)
        ]

        for threshold in thresholds:

            required = ">max"

            for app_idx, value in enumerate(
                probabilities
            ):

                if value >= threshold:

                    required = (
                        application_counts[
                            app_idx
                        ]
                    )

                    break

            row.append(
                str(required)
            )

            csv_row.append(
                required
            )

        print(
            f"{row[0]:<10}"
            f"{row[1]:>8}"
            f"{row[2]:>8}"
            f"{row[3]:>8}"
            f"{row[4]:>8}"
            f"{row[5]:>8}"
        )

        rows.append(
            csv_row
        )

    print()

    output_file = (
        get_experiment_dir(
            experiment_name
        )
        / f"{run_name}_threshold_table.csv"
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
                "apps_for_50pct",
                "apps_for_75pct",
                "apps_for_90pct",
                "apps_for_95pct",
                "apps_for_99pct",
            ]
        )

        writer.writerows(
            rows
        )

    print(
        f"Threshold table saved to:"
    )

    print(
        output_file
    )

    print()

    return rows

def generate_heatmap(experiment_name="baseline"):

    prevent_sleep()

    try:

        start_time = time.perf_counter()

        strengths = np.round(
            np.arange(
                0.20,
                0.81,
                0.05,
            ),
            2,
        )

        config = SimulationConfig()

        experiment_dir = (
            get_experiment_dir(
                experiment_name
            )
        )
        
        experiment_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        run_id = generate_run_id()

        run_name = (
            f"v{SIMULATOR_VERSION}"
            f"_apps{config.applications_max}"
            f"_trials{config.trials}"
            f"_int{config.interviews_per_program}"
            f"_screen{config.screening_noise_std}"
            f"_rank{config.ranking_noise_std}"
            f"_{run_id}"
        )

        application_counts = range(
            config.applications_min,
            config.applications_max + 1,
        )

        print()
        print("=" * 60)
        print("Generating Heat Map")
        print("=" * 60)
        print()

        heatmap, output_rows = (
            generate_heatmap_data(
                strengths,
                application_counts,
            )
        )

        heatmap = np.array(
            heatmap
        )

        threshold_rows = (
            applications_needed_table(
                strengths,
                heatmap,
                list(application_counts),
                run_name,
                experiment_name,
            )
        )

        append_threshold_table(
            threshold_rows
        )

        csv_path = (
            experiment_dir
            / f"{run_name}_heatmap_results.csv"
        )

        with open(
            csv_path,
            "w",
            newline="",
        ) as f:

            writer = csv.writer(
                f
            )

            writer.writerow(
                [
                    "strength",
                    "applications",
                    "match_probability",
                    "average_interviews",
                ]
            )

            writer.writerows(
                output_rows
            )

        append_heatmap_results(
            output_rows
        )

        plt.figure(
            figsize=(12, 8)
        )

        image = plt.imshow(
            heatmap,
            aspect="auto",
            origin="lower",
            cmap="viridis",
        )

        plt.colorbar(
            image,
            label="Match Probability"
        )

        plt.xticks(
            range(
                len(
                    list(
                        application_counts
                    )
                )
            ),
            list(
                application_counts
            ),
            rotation=90,
        )

        plt.yticks(
            range(
                len(
                    strengths
                )
            ),
            [
                f"{s:.2f}"
                for s in strengths
            ],
        )

        plt.xlabel(
            "Programs Applied To"
        )

        plt.ylabel(
            "Applicant Strength"
        )

        plt.title(
            f"{experiment_name} - "
            "Medical Physics Residency Match Probability Heat Map"
        )

        plt.tight_layout()

        png_path = (
            experiment_dir
            / f"{run_name}_heatmap.png"
        )

        plt.savefig(
            png_path,
            dpi=300,
        )

        # Uncomment for debugging
        # plt.show()

        plt.close()

        elapsed = (
            time.perf_counter()
            - start_time
        )

        save_metadata_csv(
            config,
            f"{run_name}_metadata.csv",
            elapsed,
            experiment_name,
        )

        append_metadata(
            config,
            run_name,
            elapsed,
        )

        print()

        print(
            f"CSV saved to: {csv_path}"
        )

        print(
            f"Figure saved to: {png_path}"
        )

        print(
            f"Total runtime: "
            f"{elapsed:.1f} seconds"
        )

        print()

    finally:

        allow_sleep()

if __name__ == "__main__":

    generate_heatmap()