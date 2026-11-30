import time

from src.simulation.simulation import (
    run_single_simulation
)


def run_trials(config):

    # print(
    #     f"Running {config.trials} trials..."
    # )

    matches = 0
    total_interviews = 0

    for trial in range(config.trials):

        result = run_single_simulation(
            config
        )

        if result["matched"]:
            matches += 1

        total_interviews += (
            result["interviews"]
        )

    probability = matches / config.trials

    average_interviews = (
        total_interviews
        / config.trials
    )

    # print(
    #     f"Matches: {matches}/{config.trials}"
    # )

    return (probability, average_interviews,)

def application_sweep(config):

    print(
        f"Applications range: "
        f"{config.applications_min}"
        f"-"
        f"{config.applications_max}"
    )

    results = []

    start = time.perf_counter()

    for applications in range(
        config.applications_min,
        config.applications_max + 1,
    ):

        config.programs_applied_to = (
            applications
        )

        probability, avg_interviews = (
            run_trials(config)
        )

        elapsed = (
            time.perf_counter() - start
        )

        print(
            f"{applications:2d} apps  "
            f"match={probability:.3f}  "
            f"interviews={avg_interviews:.2f}  "
            f"time={elapsed:.1f}s"
        )

        results.append(
            (
                applications,
                probability,
                avg_interviews,
            )
        )

    return results

def average_interviews_received(
    simulation_results
):
    pass