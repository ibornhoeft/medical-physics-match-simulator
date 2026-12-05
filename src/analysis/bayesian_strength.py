"""
bayesian_strength.py

Empirically calibrated 2D Bayesian grid inference for applicant Research Strength
and Clinical Strength aligned with Applicant.effective_strength().
"""

import numpy as np
import pandas as pd
from scipy.stats import norm

from src.models.config import SimulationConfig
from src.models.program import Program
from src.simulation.interview import get_base_program_research_weight


def estimate_expected_applicants(
    program: Program | None,
    config: SimulationConfig,
) -> float:
    """
    Estimates how many applicants apply to a program in the simulator:
    uses recent historical applications_received when available, otherwise
    scales by program desirability and PhD-only eligibility.
    """
    if program is not None:
        for year in (2026, 2025, 2024, 2023):
            apps = getattr(program, f"applications_received_{year}", None)
            if apps is not None and apps > 0:
                return float(apps)

        desirability = float(getattr(program, "desirability", 0.45))
        phd_factor = (
            config.phd_applicant_rate
            if getattr(program, "phd_required", False)
            else 1.0
        )
        base_pool = config.num_applicants * phd_factor
        share = np.clip(0.08 + 0.32 * desirability, 0.05, 0.55)
        return float(max(10.0, base_pool * share))

    return 45.0


def _orthogonal_effective_strength(
    r_grid: np.ndarray,
    c_grid: np.ndarray,
    w_prog: float,
) -> np.ndarray:
    """
    Matches Applicant.effective_strength(research_weight=w_prog):
    variance-preserving orthogonal z-score combination mapped back to.
    """
    w = float(np.clip(w_prog, 0.0, 1.0))
    p_r = np.clip(r_grid, 0.001, 0.999)
    p_c = np.clip(c_grid, 0.001, 0.999)

    z_r = norm.ppf(p_r)
    z_c = norm.ppf(p_c)
    z_eff = np.sqrt(w) * z_r + np.sqrt(1.0 - w) * z_c
    return norm.cdf(z_eff)


def compute_calibrated_invite_probability(
    r_grid: np.ndarray,
    c_grid: np.ndarray,
    w_prog: float,
    program: Program | None,
    config: SimulationConfig,
    interviews_per_slot: float,
) -> np.ndarray:
    """
    Computes P(interview | r, c) using Applicant.effective_strength()'s
    exact orthogonal z-score formula and the program's expected invite rate.
    """
    eff_strength = _orthogonal_effective_strength(r_grid, c_grid, w_prog)

    positions = int(getattr(program, "positions", 1)) if program is not None else 1
    expected_apps = estimate_expected_applicants(program, config)
    expected_interviews = positions * interviews_per_slot

    invite_fraction = float(
        np.clip(expected_interviews / max(1.0, expected_apps), 0.03, 0.90)
    )

    # Orthogonal z-score combination preserves the uniform [0, 1] percentile scale
    # for competitors (slightly shifted up for PhD-only pools).
    is_phd_only = (
        bool(getattr(program, "phd_required", False))
        if program is not None
        else False
    )
    phd_shift = 0.05 if is_phd_only else 0.0
    cutoff = float(np.clip(1.0 - invite_fraction + phd_shift, 0.15, 0.96))

    weight_jitter_std = abs(r_grid - c_grid) * config.program_weight_noise_std
    total_noise = np.sqrt(config.screening_noise_std**2 + weight_jitter_std**2)

    z = (eff_strength - cutoff) / np.maximum(1e-6, total_noise)
    prob = norm.cdf(z)
    return np.clip(prob, 1e-4, 1.0 - 1e-4)


def run_bayesian_strength_grid(
    active_outcomes_df: pd.DataFrame,
    prog_map: dict[str, Program],
    config: SimulationConfig,
    use_flat_prior: bool = False,
    r_prior_mean: float = 0.70,
    r_prior_std: float = 0.15,
    c_prior_mean: float = 0.20,
    c_prior_std: float = 0.15,
) -> dict:
    """
    Evaluates the 2D posterior distribution over (research_strength, clinical_strength)
    and returns summary means, 80% credible intervals, and marginal curves.
    """
    r_vals = np.round(np.linspace(0.10, 0.99, 46), 3)
    c_vals = np.round(np.linspace(0.05, 0.95, 46), 3)
    r_grid, c_grid = np.meshgrid(r_vals, c_vals, indexing="ij")

    if use_flat_prior:
        log_post = np.zeros_like(r_grid)
    else:
        log_post = -0.5 * (
            ((r_grid - r_prior_mean) / r_prior_std) ** 2
            + ((c_grid - c_prior_mean) / c_prior_std) ** 2
        )

    for _, row in active_outcomes_df.iterrows():
        p_obj = prog_map.get(row["Program"])
        p_inv = compute_calibrated_invite_probability(
            r_grid=r_grid,
            c_grid=c_grid,
            w_prog = (
                float(row["Research Wt"])
                if "Research Wt" in row and pd.notna(row["Research Wt"])
                else (get_base_program_research_weight(p_obj, config) if p_obj is not None else 0.60)
            ),
            program=p_obj,
            config=config,
            interviews_per_slot=float(row["Interviews / Slot"]),
        )
        if row["Outcome"] == "Invited":
            log_post += np.log(p_inv)
        else:
            log_post += np.log(1.0 - p_inv)

    log_post -= np.max(log_post)
    post = np.exp(log_post)
    post /= np.sum(post)

    r_marg = np.sum(post, axis=1)
    c_marg = np.sum(post, axis=0)

    r_mean = float(np.sum(r_vals * r_marg))
    c_mean = float(np.sum(c_vals * c_marg))

    r_cdf = np.cumsum(r_marg)
    c_cdf = np.cumsum(c_marg)

    r_low_idx = int(np.searchsorted(r_cdf, 0.10))
    r_high_idx = int(np.searchsorted(r_cdf, 0.90))
    c_low_idx = int(np.searchsorted(c_cdf, 0.10))
    c_high_idx = int(np.searchsorted(c_cdf, 0.90))

    return {
        "r_vals": r_vals,
        "c_vals": c_vals,
        "r_marg": r_marg,
        "c_marg": c_marg,
        "r_mean": r_mean,
        "c_mean": c_mean,
        "r_low": float(r_vals.item(r_low_idx)),
        "r_high": float(r_vals.item(r_high_idx)),
        "c_low": float(c_vals.item(c_low_idx)),
        "c_high": float(c_vals.item(c_high_idx)),
    }