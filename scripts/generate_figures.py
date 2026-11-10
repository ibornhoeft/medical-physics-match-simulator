from src.config import SimulationConfig

from src.statistics import (
    application_sweep
)

from src.visualization import (
    plot_results
)


def main():

    config = SimulationConfig()

    results = application_sweep(
        config,
        maximum=20,
    )

    plot_results(results)


if __name__ == "__main__":

    main()