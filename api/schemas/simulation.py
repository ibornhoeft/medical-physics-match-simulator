from typing import Any, Optional
from pydantic import BaseModel, Field

class SimulationConfigPayload(BaseModel):
    year: int = Field(default=2027, ge=2020, le=2027)
    trials: int = Field(default=1000, ge=10, le=200000)
    wave_size: int = Field(default=250, ge=10, le=50000)
    personalized: bool = True
    use_two_factor_strength: bool = True
    applicant_strength: float = Field(default=0.50, ge=0.0, le=1.0)
    research_strength: float = Field(default=0.70, ge=0.0, le=1.0)
    clinical_strength: float = Field(default=0.20, ge=0.0, le=1.0)
    num_applicants: int = Field(default=260, ge=10, le=2000)
    avg_applications_per_applicant: float = Field(default=40.0, ge=1.0, le=200.0)
    interviews_per_position: float = Field(default=8.0, ge=1.0, le=50.0)
    program_rank_rate: float = Field(default=0.85, ge=0.0, le=1.0)
    phd_applicant_rate: float = Field(default=0.45, ge=0.0, le=1.0)
    condition_on_outcomes: bool = True
    use_desirability_noise: bool = True
    pool_matching_runs: bool = True
    preferences_override: Optional[dict[str, Any]] = None

class PairedSimulationRequest(SimulationConfigPayload):
    baseline_ranking: Optional[list[int]] = None
    whatif_ranking: Optional[list[int]] = None

class SweepRequest(SimulationConfigPayload):
    r_values: list[float] = Field(default_factory=list)
    c_values: list[float] = Field(default_factory=list)
    trials_per_cell: int = Field(default=500, ge=10, le=50000)
    wave_trials_per_cell: int = Field(default=100, ge=10, le=10000)

class SweepCellMetrics(BaseModel):
    r: float
    c: float
    trials: int
    matches: int
    match_probability: float
    average_interviews: float
    average_matched_rank: Optional[float] = None
    pooled_run_count: int = 1
    config_hash: Optional[str] = None

class CachedSweepResponse(BaseModel):
    count: int
    cells: list[SweepCellMetrics]