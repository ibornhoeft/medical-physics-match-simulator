# SIMULATOR_VERSION = "0.1.1"

from dataclasses import dataclass, field

@dataclass
class SimulationConfig:

    year: int = 2027
    condition_on_outcomes: bool = True

    # Market size
    # num_programs: int = 140
    num_applicants: int = 441

    # Applicant pool composition
    phd_applicant_rate: float = 0.60

    # Program characteristics
    interviews_per_position: float = 12.50
    interview_desirability_slope: float = 0.40
    max_interviews_per_applicant: int = 20
    program_rank_rate: float = 0.88

    use_desirability_noise: bool = True
    default_desirability_std: float = 0.09

    ## Desirability Defaults
    new_imaging_desirability: float = 0.20
    new_therapy_desirability: float = 0.45

    # Applicant behavior
    avg_applications_per_applicant: float = 25.3
    applicant_rank_rate: float = 0.95
    applicant_rank_rate_std: float = 0.06

    preference_noise_min: float = 0.35
    preference_noise_max: float = 0.80

    # Strength
    applicant_strength: float = 0.50

    # Two-factor strength model (Research vs. Clinical)
    use_two_factor_strength: bool = True
    research_strength: float = 0.70
    clinical_strength: float = 0.20

    # Multi-tier program research weights (0.0 = purely clinical, 1.0 = purely research)
    ultra_research_weight: float = 0.95
    research_phd_weight: float = 0.80
    balanced_academic_weight: float = 0.60
    clinical_academic_weight: float = 0.35
    pure_clinical_weight: float = 0.05

    # Faculty reviewer mood/focus noise per trial on program research weight
    program_weight_noise_std: float = 0.08

    # Optional per-program weight overrides (e.g., {"University of Rochester": 0.60})
    program_weight_overrides: dict[str, float] = field(default_factory=dict)

    # Ranking uncertainty
    screening_noise_std: float = 0.25
    interview_noise_std: float = 0.15
    ranking_noise_std: float = 0.65

    # Application Parameters
    # application_count_lognorm_sigma: float = 0.60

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