import asyncio
import json
import math
import time
from typing import AsyncGenerator
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse

from api.schemas.simulation import PairedSimulationRequest, SimulationConfigPayload
from api.services.worker_pool import (
    _worker_paired_batch,
    _worker_single_batch,
    build_sim_config,
    merge_snapshots,
    pool_manager,
    resolve_effective_preferences,
)
from src.data.database import compute_config_hash, load_pooled_results, save_simulation_run

router = APIRouter(prefix="/api/simulate", tags=["simulation"])


def _sse_event(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _summarize_snapshot(snap: dict) -> dict:
    return {
        "trials": snap["trials"],
        "matches": snap["matches"],
        "match_probability": snap["match_probability"],
        "average_interviews": snap["average_interviews"],
        "average_matched_rank": snap.get("average_matched_rank"),
        "matched_programs": {str(k): v for k, v in snap.get("matched_programs", {}).items()},
        "interviewed_programs": {str(k): v for k, v in snap.get("interviewed_programs", {}).items()},
        "pooled_run_count": snap.get("pooled_run_count", 1),
        "config_hash": snap.get("config_hash"),
    }


@router.post("/cancel/{job_id}")
def cancel_simulation_job(job_id: str) -> dict:
    cancelled = pool_manager.cancel_job(job_id)
    if not cancelled:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found or already completed")
    return {"job_id": job_id, "cancelled": True}


@router.post("/stream")
async def stream_simulation(payload: SimulationConfigPayload, request: Request) -> StreamingResponse:
    cfg = build_sim_config(payload)
    prefs = resolve_effective_preferences(payload)
    cfg_hash, _ = compute_config_hash(cfg, prefs, personalized=payload.personalized)
    pooled_existing = load_pooled_results(cfg_hash) if payload.pool_matching_runs else None

    job_id, cancel_event = pool_manager.register_job()

    async def event_generator() -> AsyncGenerator[str, None]:
        t0 = time.perf_counter()
        loop = asyncio.get_running_loop()
        executor = pool_manager.get_executor()

        try:
            yield _sse_event(
                "pool_init",
                {
                    "job_id": job_id,
                    "wave": 0,
                    "config_hash": cfg_hash,
                    "pooled": _summarize_snapshot(pooled_existing) if pooled_existing else None,
                },
            )

            total_trials = payload.trials
            wave_size = min(payload.wave_size, total_trials)
            num_waves = math.ceil(total_trials / wave_size)
            new_accum = None

            for wave_idx in range(1, num_waves + 1):
                if cancel_event.is_set() or await request.is_disconnected():
                    cancel_event.set()
                    yield _sse_event("cancelled", {"job_id": job_id, "wave": wave_idx - 1})
                    return

                remaining = total_trials - (wave_idx - 1) * wave_size
                this_wave_trials = min(wave_size, remaining)

                # Split wave across available worker processes
                n_chunks = min(pool_manager.max_workers, max(1, this_wave_trials // 25))
                base_chunk = this_wave_trials // n_chunks
                rem = this_wave_trials % n_chunks
                chunk_sizes = [base_chunk + (1 if i < rem else 0) for i in range(n_chunks)]

                tasks = [
                    loop.run_in_executor(
                        executor,
                        _worker_single_batch,
                        (cfg, c_size, prefs, payload.personalized),
                    )
                    for c_size in chunk_sizes
                    if c_size > 0
                ]
                batch_results = await asyncio.gather(*tasks)

                for b_res in batch_results:
                    new_accum = merge_snapshots(new_accum, b_res)

                display_snap = (
                    merge_snapshots(pooled_existing, new_accum)
                    if (payload.pool_matching_runs and pooled_existing is not None)
                    else new_accum
                )
                assert display_snap is not None

                yield _sse_event(
                    "wave_progress",
                    {
                        "job_id": job_id,
                        "wave": wave_idx,
                        "total_waves": num_waves,
                        "elapsed_seconds": round(time.perf_counter() - t0, 3),
                        "summary": _summarize_snapshot(display_snap),
                    },
                )

            assert new_accum is not None
            new_accum["runtime"] = round(time.perf_counter() - t0, 3)
            saved_hash = save_simulation_run(cfg, prefs, new_accum)
            final_snap = (
                (load_pooled_results(saved_hash) if payload.pool_matching_runs else new_accum)
                or new_accum
            )
            final_snap["config_hash"] = saved_hash

            yield _sse_event(
                "complete",
                {
                    "job_id": job_id,
                    "config_hash": saved_hash,
                    "elapsed_seconds": round(time.perf_counter() - t0, 3),
                    "summary": _summarize_snapshot(final_snap),
                },
            )
        finally:
            pool_manager.finish_job(job_id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/paired")
async def stream_paired_simulation(payload: PairedSimulationRequest, request: Request) -> StreamingResponse:
    cfg = build_sim_config(payload)
    base_prefs = resolve_effective_preferences(payload)
    if payload.baseline_ranking is not None:
        base_prefs = {**base_prefs, "ranking": list(payload.baseline_ranking)}

    wi_ranking = (
        list(payload.whatif_ranking)
        if payload.whatif_ranking is not None
        else list(base_prefs.get("whatif_ranking", base_prefs.get("ranking", [])))
    )
    wi_prefs = {**base_prefs, "ranking": wi_ranking}

    job_id, cancel_event = pool_manager.register_job()

    async def event_generator() -> AsyncGenerator[str, None]:
        t0 = time.perf_counter()
        loop = asyncio.get_running_loop()
        executor = pool_manager.get_executor()

        try:
            total_trials = payload.trials
            wave_size = min(payload.wave_size, total_trials)
            num_waves = math.ceil(total_trials / wave_size)
            accum_base = None
            accum_wi = None

            for wave_idx in range(1, num_waves + 1):
                if cancel_event.is_set() or await request.is_disconnected():
                    cancel_event.set()
                    yield _sse_event("cancelled", {"job_id": job_id, "wave": wave_idx - 1})
                    return

                remaining = total_trials - (wave_idx - 1) * wave_size
                this_wave_trials = min(wave_size, remaining)

                n_chunks = min(pool_manager.max_workers, max(1, this_wave_trials // 25))
                base_chunk = this_wave_trials // n_chunks
                rem = this_wave_trials % n_chunks
                chunk_sizes = [base_chunk + (1 if i < rem else 0) for i in range(n_chunks)]

                tasks = [
                    loop.run_in_executor(
                        executor,
                        _worker_paired_batch,
                        (cfg, c_size, base_prefs, wi_prefs),
                    )
                    for c_size in chunk_sizes
                    if c_size > 0
                ]
                pairs = await asyncio.gather(*tasks)

                for res_a, res_b in pairs:
                    accum_base = merge_snapshots(accum_base, res_a)
                    accum_wi = merge_snapshots(accum_wi, res_b)

                assert accum_base is not None and accum_wi is not None
                delta_prob = accum_wi["match_probability"] - accum_base["match_probability"]

                event_name = "complete" if wave_idx == num_waves else "wave_progress"
                yield _sse_event(
                    event_name,
                    {
                        "job_id": job_id,
                        "wave": wave_idx,
                        "total_waves": num_waves,
                        "elapsed_seconds": round(time.perf_counter() - t0, 3),
                        "baseline": _summarize_snapshot(accum_base),
                        "whatif": _summarize_snapshot(accum_wi),
                        "delta_match_probability": delta_prob,
                    },
                )
        finally:
            pool_manager.finish_job(job_id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )