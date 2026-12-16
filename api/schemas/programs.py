from typing import Optional
from pydantic import BaseModel


class ProgramOut(BaseModel):
    id: int
    program_id: int
    name: str
    track: str
    positions: int
    desirability: float
    desirability_std: float
    match_program: bool
    match_code: Optional[str] = None
    phd_required: bool = False
    historical_group: Optional[str] = None
    historical_desirability: Optional[float] = None
    historical_sample_size: int = 0
    historical_reliability: str = "Missing"

    model_config = {"from_attributes": True}


class ProgramListResponse(BaseModel):
    year: int
    match_only: bool
    count: int
    programs: list[ProgramOut]


class ProgramYearsResponse(BaseModel):
    years: list[int]
    default_year: int