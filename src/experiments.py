"""
experiments.py

Shared experiment logic used by:

    generate_heatmap.py

    strength_sensitivity.py
"""

from src.config import (
    SimulationConfig,
)

from src.program_loader import load_programs

from src.statistics import (
    run_trials,
)


def generate_heatmap_data(
    strengths,
    application_counts,
):
    """
    Generate heatmap data.

    Returns:

    heatmap
    output_rows
    """

    heatmap = []

    output_rows = []

    base_programs = (
        load_programs()
    )

    for strength in strengths:

        row = []

        print()

        print(
            f"Strength {strength:.2f}"
        )

        for applications in application_counts:

            config = SimulationConfig(
                applicant_strength=float(
                    strength
                )
            )

            config.programs_applied_to = (
                applications
            )

            probability, avg_interviews = (
                run_trials(
                    config
                )
            )

            row.append(
                probability
            )

            output_rows.append(
                [
                    float(strength),
                    applications,
                    probability,
                    avg_interviews,
                ]
            )

            print(
                f"  apps={applications:2d} "
                f"match={probability:.3f}"
            )

        heatmap.append(
            row
        )

    return (
        heatmap,
        output_rows,
    )