from typing import Literal, Optional
from pydantic import BaseModel, Field


class OutcomeObservation(BaseModel):
    program_id: int
    outcome: Literal["Invited", "Rejected", "Waitlisted", "Pending"]
    interviews_per_slot: Optional[float] = None
    research_weight: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class EstimateStrengthRequest(BaseModel):
    year: int = 2027
    observations: list[OutcomeObservation] = Field(default_factory=list)
    use_flat_prior: bool = False
    r_prior_mean: float = Field(default=0.70, ge=0.0, le=1.0)
    r_prior_std: float = Field(default=0.15, gt=0.0, le=1.0)
    c_prior_mean: float = Field(default=0.20, ge=0.0, le=1.0)
    c_prior_std: float = Field(default=0.15, gt=0.0, le=1.0)
    interviews_per_slot_default: float = Field(default=8.0, gt=0.0)


class EstimateStrengthResponse(BaseModel):
    r_vals: list[float]
    c_vals: list[float]
    r_marg: list[float]
    c_marg: list[float]
    r_mean: float
    c_mean: float
    r_low: float
    r_high: float
    c_low: float
    c_high: float
    active_count: int