from src.simulation.preference_generation import (
    generate_strength
)


def test_strength_range():

    for _ in range(1000):

        strength = (
            generate_strength()
        )

        assert (
            0.0
            <= strength
            <= 1.0
        )