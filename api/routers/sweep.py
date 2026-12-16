import asyncio
import json
import math
import time
from typing import AsyncGenerator
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from api.schemas.simulation import (
    CachedSweepResponse,
    SimulationConfigPayload,
    SweepCellMetrics,
    SweepRequest,
)
from api.services.worker_pool import (
    _worker_sweep_batch,
    build_sim_config,
    finalize_sweep_cell,
    find_all_cached_sweep_points,
    merge_snapshots,
    pool_manager,
    resolve_effective_preferences,
)

router = APIRouter(prefix="/api/sweep", tags=["sweep"])

DEFAULT_GRID = [round(0.15 + 0.10 * i, 2) for i in range(8)]  # 0.15 .. 0.85


def _sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _cell_to_schema(r_val: float, c_val: float, snap: dict) -> dict:
    return SweepCellMetrics(
        r=r_val,
        c=c_val,
        trials=snap["trials"],
        matches=snap["matches"],
        match_probability=snap["match_probability"],
        average_interviews=snap["average_interviews"],
        average_matched_rank=snap.get("average_matched_rank"),
        pooled_run_count=snap.get("pooled_run_count", 1),
        config_hash=snap.get("config_hash"),
    ).model_dump()


@router.get("/cached", response_model=CachedSweepResponse)
def get_cached_sweep(year: int = 2027) -> CachedSweepResponse:
    base_payload = SimulationConfigPayload(year=year)
    cfg = build_sim_config(base_payload)
    prefs = resolve_effective_preferences(base_payload)
    cached_map = find_all_cached_sweep_points(cfg, prefs)
    cells = [
        SweepCellMetrics(
            r=r_val,
            c=c_val,
            trials=snap["trials"],
            matches=snap["matches"],
            match_probability=snap["match_probability"],
            average_interviews=snap["average_interviews"],
            average_matched_rank=snap.get("average_matched_rank"),
            pooled_run_count=snap.get("pooled_run_count", 1),
            config_hash=snap.get("config_hash"),
        )
        for (r_val, c_val), snap in cached_map.items()
    ]
    return CachedSweepResponse(count=len(cells), cells=cells)


@router.post("/stream")
async def stream_sweep(payload: SweepRequest, request: Request) -> StreamingResponse:
    cfg = build_sim_config(payload)
    prefs = resolve_effective_preferences(payload)
    r_axis = sorted({round(float(x), 2) for x in (payload.r_values or DEFAULT_GRID)})
    c_axis = sorted({round(float(x), 2) for x in (payload.c_values or DEFAULT_GRID)})
    grid_points = [(r, c) for r in r_axis for c in c_axis]

    cached_map = find_all_cached_sweep_points(cfg, prefs) if payload.pool_matching_runs else {}
    job_id, cancel_event = pool_manager.register_job()

    async def event_generator() -> AsyncGenerator[str, None]:
        t0 = time.perf_counter()
        loop = asyncio.get_running_loop()
        executor = pool_manager.get_executor()

        try:
            init_cells = [
                _cell_to_schema(r, c, cached_map[(r, c)])
                for (r, c) in grid_points
                if (r, c) in cached_map
            ]
            yield _sse_event(
                "pool_init",
                {
                    "job_id": job_id,
                    "wave": 0,
                    "grid_size": len(grid_points),
                    "cells": init_cells,
                },
            )

            total_per_cell = payload.trials_per_cell
            wave_trials = min(payload.wave_trials_per_cell, total_per_cell)
            num_waves = math.ceil(total_per_cell / wave_trials)
            new_accum_map: dict[tuple[float, float], dict] = {}

            for wave_idx in range(1, num_waves + 1):
                if cancel_event.is_set() or await request.is_disconnected():
                    cancel_event.set()
                    yield _sse_event("cancelled", {"job_id": job_id, "wave": wave_idx - 1})
                    return

                remaining = total_per_cell - (wave_idx - 1) * wave_trials
                this_wave_trials = min(wave_trials, remaining)

                tasks = [
                    loop.run_in_executor(
                        executor,
                        _worker_sweep_batch,
                        (cfg, r, c, this_wave_trials, prefs),
                    )
                    for (r, c) in grid_points
                ]
                wave_results = await asyncio.gather(*tasks)

                merged_cells = []
                for (r, c), batch_snap in wave_results:
                    new_accum_map[(r, c)] = merge_snapshots(new_accum_map.get((r, c)), batch_snap)
                    display_snap = (
                        merge_snapshots(cached_map[(r, c)], new_accum_map[(r, c)])
                        if (r, c) in cached_map
                        else new_accum_map[(r, c)]
                    )
                    merged_cells.append(_cell_to_schema(r, c, display_snap))

                yield _sse_event(
                    "wave_progress",
                    {
                        "job_id": job_id,
                        "wave": wave_idx,
                        "total_waves": num_waves,
                        "elapsed_seconds": round(time.perf_counter() - t0, 3),
                        "cells": merged_cells,
                    },
                )

            final_cells = []
            for (r, c) in grid_points:
                final_snap = finalize_sweep_cell(
                    cfg,
                    r,
                    c,
                    new_accum_map[(r, c)],
                    prefs,
                    payload.pool_matching_runs,
                )
                final_cells.append(_cell_to_schema(r, c, final_snap))

            yield _sse_event(
                "complete",
                {
                    "job_id": job_id,
                    "elapsed_seconds": round(time.perf_counter() - t0, 3),
                    "cells": final_cells,
                },
            )
        finally:
            pool_manager.finish_job(job_id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )