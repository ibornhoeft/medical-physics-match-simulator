# SIMULATOR_VERSION = "0.1.1"

from dataclasses import dataclass

@dataclass
class SimulationConfig:

    year: int = 2027

    # Market size
    # num_programs: int = 140
    num_applicants: int = 441

    # Applicant pool composition
    phd_applicant_rate: float = 0.60

    # Program characteristics
    # program_desirability_min = 0.0
    # program_desirability_max = 0.25
    # positions_per_program: int = 1
    interviews_per_position: int = 15.50
    program_rank_rate: float = 1.00

    # Applicant behavior
    avg_applications_per_applicant: float = 25.3
    # application_count_std: float = 12.0
    
    preference_noise_min: float = 0.50
    preference_noise_max: float = 1.00

    # Strength
    applicant_strength: float = 0.50

    # Ranking uncertainty
    screening_noise_std: float = 0.25
    interview_noise_std: float = 0.15
    ranking_noise_std: float = 0.50

    # Application Parameters
    application_count_lognorm_sigma: float = 0.60

    application_distribution: str = (
        "negative_binomial"
    )

    application_count_std: float = 15.0
    application_dispersion: float = 2.60

    # applications_min: int = 1s
    # applications_max: int = 40

    # Monte Carlo
    trials: int = 100

    match_only: bool = True