# SIMULATOR_VERSION = "0.1.1"

from dataclasses import dataclass

@dataclass
class SimulationConfig:

    # Market size
    num_programs: int = 140
    num_applicants: int = 430

    # Program characteristics
    program_desirability_min = 0.0
    program_desirability_max = 0.25
    positions_per_program: int = 1
    interviews_per_position: int = 12

    # Applicant behavior
    programs_applied_to: int = 25
    avg_applications_per_applicant: int = 26

    # Strength
    applicant_strength: float = 0.60

    # Ranking uncertainty
    screening_noise_std: float = 0.25
    interview_noise_std: float = 0.15
    ranking_noise_std: float = 0.50

    applications_min: int = 1
    applications_max: int = 40

    # Monte Carlo
    trials: int = 10

    match_only: bool = True