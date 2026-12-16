import pandas as pd
from fastapi import APIRouter, HTTPException

from api.schemas.estimator import EstimateStrengthRequest, EstimateStrengthResponse
from src.analysis.bayesian_strength import run_bayesian_strength_grid
from src.data.program_loader import load_programs
from src.models.config import SimulationConfig

router = APIRouter(prefix="/api", tags=["estimator"])


@router.post("/estimate-strength", response_model=EstimateStrengthResponse)
def estimate_strength(payload: EstimateStrengthRequest) -> EstimateStrengthResponse:
    try:
        cfg = SimulationConfig()
        programs_by_idx = load_programs(year=payload.year, match_only=False, config=cfg)
        prog_map = {p.name: p for p in programs_by_idx.values()}
        id_to_name = {p.program_id: p.name for p in programs_by_idx.values()}

        rows = []
        for obs in payload.observations:
            if obs.outcome not in ("Invited", "Rejected"):
                continue
            prog_name = id_to_name.get(obs.program_id)
            if not prog_name:
                continue
            rows.append(
                {
                    "Program": prog_name,
                    "Outcome": obs.outcome,
                    "Interviews / Slot": obs.interviews_per_slot or payload.interviews_per_slot_default,
                    "Research Wt": obs.research_weight,
                }
            )

        active_df = pd.DataFrame(
            rows,
            columns=["Program", "Outcome", "Interviews / Slot", "Research Wt"],
        )

        result = run_bayesian_strength_grid(
            active_outcomes_df=active_df,
            prog_map=prog_map,
            config=cfg,
            use_flat_prior=payload.use_flat_prior,
            r_prior_mean=payload.r_prior_mean,
            r_prior_std=payload.r_prior_std,
            c_prior_mean=payload.c_prior_mean,
            c_prior_std=payload.c_prior_std,
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Strength estimation failed: {exc}") from exc

    return EstimateStrengthResponse(
        r_vals=result["r_vals"].tolist(),
        c_vals=result["c_vals"].tolist(),
        r_marg=result["r_marg"].tolist(),
        c_marg=result["c_marg"].tolist(),
        r_mean=result["r_mean"],
        c_mean=result["c_mean"],
        r_low=result["r_low"],
        r_high=result["r_high"],
        c_low=result["c_low"],
        c_high=result["c_high"],
        active_count=len(active_df),
    )