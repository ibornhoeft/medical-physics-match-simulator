from src.models.config import SimulationConfig
from src.simulation.simulation import run_single_simulation


def test_simulation_runs():
    config = SimulationConfig(trials=1)
    result = run_single_simulation(config)

    assert isinstance(result, dict)
    assert isinstance(result["matched"], bool)
    assert isinstance(result["interviews"], int)
    assert 0 <= result["interviews"] <= config.max_interviews_per_applicant