from src.models.config import SimulationConfig

from src.analysis.statistics import (
    application_sweep
)

from src.output.visualization import (
    plot_results
)


config = SimulationConfig(

    num_programs=140,

    num_applicants=250,

    positions_per_program=1,

    programs_applied_to=20,

    applicant_strength=0.50,

    trials=100,
)

config.avg_applications_per_applicant = 20

results = application_sweep(
    config,
    maximum=20,
)

plot_results(
    results
)