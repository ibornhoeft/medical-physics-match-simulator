from typing import Any
from pydantic import BaseModel, Field


class PreferencesPayload(BaseModel):
    name: str = "Applicant"
    ranking: list[int] = Field(default_factory=list)
    tier1_cutoff: int = 15
    tier2_cutoff: int = 20
    interested_programs: list[int] = Field(default_factory=list)
    applied_programs: list[int] = Field(default_factory=list)
    program_statuses: dict[int, str] = Field(default_factory=dict)
    interview_outcomes: dict[int, Any] = Field(default_factory=dict)
    program_weight_overrides: dict[int, float] = Field(default_factory=dict)
    whatif_ranking: list[int] = Field(default_factory=list)
    whatif_t1: int = 15
    whatif_t2: int = 20
    app_settings: dict[str, Any] = Field(default_factory=dict)


class PreferencesResponse(PreferencesPayload):
    updated: bool = False