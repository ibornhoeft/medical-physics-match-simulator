from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routers import estimator, preferences, programs, simulation, sweep
from api.services.worker_pool import pool_manager
from src.simulation import version as sim_version


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool_manager.start()
    yield
    pool_manager.shutdown()


app = FastAPI(
    title="Medical Physics Residency Match Simulator API",
    version="2.0.0",
    description="Decoupled REST & SSE API over the validated v1.2.5 simulation engine.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "capacitor://localhost",
        "http://localhost",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(programs.router)
app.include_router(preferences.router)
app.include_router(estimator.router)
app.include_router(simulation.router)
app.include_router(sweep.router)


@app.get("/api/health", tags=["system"])
def health_check() -> dict:
    engine_ver = getattr(sim_version, "__version__", getattr(sim_version, "VERSION", "1.2.5"))
    return {
        "status": "ok",
        "api_version": "2.0.0",
        "engine_version": engine_ver,
        "max_workers": pool_manager.max_workers,
    }