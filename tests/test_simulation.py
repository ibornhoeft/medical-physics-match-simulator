from src.config import SimulationConfig

from src.simulation import (
    run_single_simulation
)


def test_simulation_runs():

    config = SimulationConfig(
        trials=1
    )

    result = (
        run_single_simulation(
            config
        )
    )

    assert isinstance(
        result,
        bool,
    )