from fastapi import APIRouter, HTTPException, Query

from api.schemas.programs import ProgramListResponse, ProgramOut, ProgramYearsResponse
from src.data.program_loader import load_programs

router = APIRouter(prefix="/api/programs", tags=["programs"])

AVAILABLE_YEARS = list(range(2020, 2028))


@router.get("/years", response_model=ProgramYearsResponse)
def get_available_years() -> ProgramYearsResponse:
    return ProgramYearsResponse(
        years=AVAILABLE_YEARS,
        default_year=2027,
    )


@router.get("", response_model=ProgramListResponse)
def list_programs(
    year: int = Query(default=2027, ge=2020, le=2027, description="Match cycle year"),
    match_only: bool = Query(default=True, description="Filter to NMS match-participating programs"),
) -> ProgramListResponse:
    try:
        programs_dict = load_programs(year=year, match_only=match_only)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"Program database not found: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    programs = [ProgramOut.model_validate(p) for p in programs_dict.values()]
    return ProgramListResponse(
        year=year,
        match_only=match_only,
        count=len(programs),
        programs=programs,
    )