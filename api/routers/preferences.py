import json
from fastapi import APIRouter, HTTPException

from api.schemas.preferences import PreferencesPayload, PreferencesResponse
from src.data.applicant_loader import (
    load_applicant_preferences,
    normalize_preferences_dict,
    resolve_preferences_path,
)

router = APIRouter(prefix="/api/preferences", tags=["preferences"])

@router.get("", response_model=PreferencesResponse)
def get_preferences() -> PreferencesResponse:
    try:
        data = load_applicant_preferences(path=resolve_preferences_path())
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to load preferences: {exc}") from exc

    return PreferencesResponse(**data, updated=False)

@router.put("", response_model=PreferencesResponse)
def update_preferences(payload: PreferencesPayload) -> PreferencesResponse:
    try:
        normalized = normalize_preferences_dict(payload.model_dump())
        serializable = {
            **normalized,
            "program_statuses": {str(k): v for k, v in normalized["program_statuses"].items()},
            "interview_outcomes": {str(k): v for k, v in normalized["interview_outcomes"].items()},
            "program_weight_overrides": {str(k): v for k, v in normalized["program_weight_overrides"].items()},
        }
        target_path = resolve_preferences_path()
        target_path.parent.mkdir(parents=True, exist_ok=True)
        with open(target_path, "w", encoding="utf-8") as f:
            json.dump(serializable, f, indent=4)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to save preferences: {exc}") from exc

    return PreferencesResponse(**normalized, updated=True)