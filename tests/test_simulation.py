from src.models.config import SimulationConfig
from src.simulation.simulation import run_paired_simulation, run_single_simulation


def test_simulation_runs():
    config = SimulationConfig(trials=1)
    result = run_single_simulation(config)

    assert isinstance(result, dict)
    assert isinstance(result["matched"], bool)
    assert isinstance(result["interviews"], int)
    assert 0 <= result["interviews"] <= config.max_interviews_per_applicant


def test_paired_simulation_identical_rols_zero_delta():
    config = SimulationConfig(trials=1)
    prefs = {"ranking": [1,2], "tier1_cutoff": 1, "tier2_cutoff": 2}
    res_a, res_b = run_paired_simulation(config, prefs, prefs)

    assert res_a["matched"] == res_b["matched"]
    assert res_a["matched_program"] == res_b["matched_program"]