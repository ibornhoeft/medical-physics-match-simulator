from src.models.config import SimulationConfig
from src.simulation.simulation import run_single_simulation


def main():

    config = SimulationConfig()

    result = run_single_simulation(
        config,
        diagnostics=True,
    )

    print()

    print(
        f"Matched: {result['matched']}"
    )

    print(
        f"Interviews: {result['interviews']}"
    )

    print()


if __name__ == "__main__":

    main()