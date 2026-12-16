"""
bayesian_strength.py

Empirically calibrated 2D Bayesian grid inference for applicant Research Strength,
Clinical Strength, program research weights, and posterior-weighted sweep metrics.
"""

import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator
from scipy.stats import beta as beta_dist, norm

from src.models.config import SimulationConfig
from src.models.program import Program
from src.simulation.interview import get_base_program_research_weight


def estimate_expected_applicants(program: Program | None, config: SimulationConfig) -> float:
    if program is not None:
        for year in (2026, 2025, 2024, 2023):
            apps = getattr(program, f"applications_received_{year}", None)
            if apps is not None and apps > 0:
                return float(apps)
        desirability = float(getattr(program, "desirability", 0.45))
        phd_factor = config.phd_applicant_rate if getattr(program, "phd_required", False) else 1.0
        share = np.clip(0.08 + 0.32 * desirability, 0.05, 0.55)
        return float(max(10.0, config.num_applicants * phd_factor * share))
    return 45.0


def _orthogonal_effective_strength(r_grid: np.ndarray, c_grid: np.ndarray, w_prog: float | np.ndarray) -> np.ndarray:
    w = np.clip(w_prog, 0.0, 1.0)
    z_r = norm.ppf(np.clip(r_grid, 0.001, 0.999))
    z_c = norm.ppf(np.clip(c_grid, 0.001, 0.999))
    return norm.cdf(np.sqrt(w) * z_r + np.sqrt(1.0 - w) * z_c)


def compute_calibrated_invite_probability(
    r_grid: np.ndarray,
    c_grid: np.ndarray,
    w_prog: float | np.ndarray,
    program: Program | None,
    config: SimulationConfig,
    interviews_per_slot: float,
) -> np.ndarray:
    eff_strength = _orthogonal_effective_strength(r_grid, c_grid, w_prog)
    positions = int(getattr(program, "positions", 1)) if program is not None else 1
    expected_apps = estimate_expected_applicants(program, config)
    invite_fraction = float(np.clip((positions * interviews_per_slot) / max(1.0, expected_apps), 0.03, 0.90))
    phd_shift = 0.05 if (program is not None and getattr(program, "phd_required", False)) else 0.0
    cutoff = float(np.clip(1.0 - invite_fraction + phd_shift, 0.15, 0.96))

    total_noise = np.sqrt(config.screening_noise_std**2 + (abs(r_grid - c_grid) * config.program_weight_noise_std) ** 2)
    prob = norm.cdf((eff_strength - cutoff) / np.maximum(1e-6, total_noise))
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
    r_vals = np.round(np.linspace(0.10, 0.99, 46), 3)
    c_vals = np.round(np.linspace(0.05, 0.95, 46), 3)
    r_grid, c_grid = np.meshgrid(r_vals, c_vals, indexing="ij")

    log_post = np.zeros_like(r_grid) if use_flat_prior else -0.5 * (
        ((r_grid - r_prior_mean) / r_prior_std) ** 2 + ((c_grid - c_prior_mean) / c_prior_std) ** 2
    )

    for _, row in active_outcomes_df.iterrows():
        p_obj = prog_map.get(row["Program"])
        w_val = (
            float(row["Research Wt"])
            if "Research Wt" in row and pd.notna(row["Research Wt"])
            else (get_base_program_research_weight(p_obj, config) if p_obj is not None else 0.60)
        )
        p_inv = compute_calibrated_invite_probability(
            r_grid, c_grid, w_val, p_obj, config, float(row["Interviews / Slot"]),
        )
        log_post += np.log(p_inv) if row["Outcome"] == "Invited" else np.log(1.0 - p_inv)

    log_post -= np.max(log_post)
    post = np.exp(log_post)
    post /= np.sum(post)

    r_marg, c_marg = np.sum(post, axis=1), np.sum(post, axis=0)
    r_cdf, c_cdf = np.cumsum(r_marg), np.cumsum(c_marg)
    return {
        "r_vals": r_vals, "c_vals": c_vals, "post_2d": post,
        "r_marg": r_marg, "c_marg": c_marg,
        "r_mean": float(np.sum(r_vals * r_marg)), "c_mean": float(np.sum(c_vals * c_marg)),
        "r_low": float(r_vals[int(np.searchsorted(r_cdf, 0.10))]),
        "r_high": float(r_vals[int(np.searchsorted(r_cdf, 0.90))]),
        "c_low": float(c_vals[int(np.searchsorted(c_cdf, 0.10))]),
        "c_high": float(c_vals[int(np.searchsorted(c_cdf, 0.90))]),
    }


def infer_program_research_weights(
    active_outcomes_df: pd.DataFrame,
    prog_map: dict[str, Program],
    config: SimulationConfig,
    post_res: dict,
    prior_concentration: float = 8.0,
) -> pd.DataFrame:
    """
    Reverse-engineers posterior research weight w_j in [0, 1] for each observed program
    by combining a Beta prior centered on its archetype weight w_0 with the outcome
    likelihood marginalized over the applicant's 2D (R, C) posterior.
    """
    w_grid = np.linspace(0.01, 0.99, 50)
    r_grid, c_grid = np.meshgrid(post_res["r_vals"], post_res["c_vals"], indexing="ij")
    post_2d = post_res["post_2d"]

    out_rows = []
    for _, row in active_outcomes_df.iterrows():
        name = str(row["Program"])
        p_obj = prog_map.get(name)
        w0 = float(np.clip(get_base_program_research_weight(p_obj, config) if p_obj else 0.60, 0.03, 0.97))
        alpha, beta_p = w0 * prior_concentration, (1.0 - w0) * prior_concentration
        prior_w = beta_dist.pdf(w_grid, alpha, beta_p)
        prior_w /= np.sum(prior_w)

        # Marginalize P(outcome | w, r, c) over 2D applicant posterior
        p_inv_3d = compute_calibrated_invite_probability(
            r_grid[:, :, None], c_grid[:, :, None], w_grid[None, None, :],
            p_obj, config, float(row["Interviews / Slot"]),
        )
        like_3d = p_inv_3d if row["Outcome"] == "Invited" else (1.0 - p_inv_3d)
        marg_like_w = np.sum(like_3d * post_2d[:, :, None], axis=(0, 1))

        post_w = prior_w * marg_like_w
        post_w /= np.sum(post_w)
        w_mean = float(np.sum(w_grid * post_w))
        w_cdf = np.cumsum(post_w)
        out_rows.append({
            "_pid": int(row["_pid"]),
            "Program": name,
            "Outcome": row["Outcome"],
            "Default Wt": round(w0, 2),
            "Inferred Wt": round(w_mean, 2),
            "Shift (Δw)": round(w_mean - w0, 2),
            "80% Credible Range": f"{w_grid[int(np.searchsorted(w_cdf, 0.10))]:.2f} – {w_grid[int(np.searchsorted(w_cdf, 0.90))]:.2f}",
        })
    return pd.DataFrame(out_rows)


def compute_posterior_weighted_sweep(sweep_df: pd.DataFrame, post_res: dict) -> dict[str, float] | None:
    """
    Integrates 2D Strength Sweep outcomes against the applicant's normalized 2D Bayesian
    posterior P(R, C | Outcomes) over the swept grid cells.
    """
    valid = sweep_df.dropna(subset=["Match Odds (%)"]).copy()
    if valid.empty or "post_2d" not in post_res:
        return None
    interp = RegularGridInterpolator(
        (post_res["r_vals"], post_res["c_vals"]), post_res["post_2d"],
        bounds_error=False, fill_value=0.0,
    )
    pts = valid[["Research", "Clinical"]].to_numpy(dtype=float)
    weights = np.maximum(1e-12, interp(pts))
    weights /= np.sum(weights)

    ranks = valid["Avg Matched Rank"]
    rank_mask = ranks.notna().to_numpy()
    exp_rank = float(np.sum(weights[rank_mask] * ranks[rank_mask].to_numpy()) / max(1e-12, np.sum(weights[rank_mask]))) if np.any(rank_mask) else float("nan")
    return {
        "weighted_match_odds": float(np.sum(weights * valid["Match Odds (%)"].to_numpy())),
        "weighted_interviews": float(np.sum(weights * valid["Avg Interviews"].to_numpy())),
        "weighted_rank": exp_rank,
        "unweighted_match_odds": float(valid["Match Odds (%)"].mean()),
    }

def build_posterior_weighted_snapshot(
    cell_results: dict[tuple[float, float], dict],
    post_res: dict,
) -> dict | None:
    """
    Synthesizes a complete posterior-weighted simulation snapshot matching
    results_view.py's exact schema (matched_programs, interviewed_programs, matched_ranks_list).
    """
    valid_cells = [
        (rc, res)
        for rc, res in cell_results.items()
        if res and res.get("trials", 0) > 0
    ]
    if not valid_cells or "post_2d" not in post_res:
        return None

    interp = RegularGridInterpolator(
        (post_res["r_vals"], post_res["c_vals"]),
        post_res["post_2d"],
        bounds_error=False,
        fill_value=0.0,
    )
    pts = np.array([[rc[0], rc[1]] for rc, _ in valid_cells], dtype=float)
    weights = np.maximum(1e-12, interp(pts))
    weights /= np.sum(weights)

    n_synth = 10000
    w_match = float(sum(w * float(r.get("match_probability", 0.0)) for w, (_, r) in zip(weights, valid_cells)))
    w_int = float(sum(w * float(r.get("average_interviews", 0.0)) for w, (_, r) in zip(weights, valid_cells)))

    rank_pairs = [
        (w, float(r["average_matched_rank"]))
        for w, (_, r) in zip(weights, valid_cells)
        if r.get("average_matched_rank") is not None
    ]
    w_rank = (
        float(sum(w * rk for w, rk in rank_pairs) / max(1e-12, sum(w for w, _ in rank_pairs)))
        if rank_pairs
        else None
    )

    all_m_pids = set().union(*(r.get("matched_programs", {}).keys() for _, r in valid_cells))
    w_matched_progs = {
        pid: int(round(n_synth * sum(
            w * (float(r.get("matched_programs", {}).get(pid, 0)) / max(1, int(r["trials"])))
            for w, (_, r) in zip(weights, valid_cells)
        )))
        for pid in all_m_pids
    }

    all_i_pids = set().union(*(r.get("interviewed_programs", {}).keys() for _, r in valid_cells))
    w_int_progs = {
        pid: int(round(n_synth * sum(
            w * (float(r.get("interviewed_programs", {}).get(pid, 0)) / max(1, int(r["trials"])))
            for w, (_, r) in zip(weights, valid_cells)
        )))
        for pid in all_i_pids
    }

    weighted_ranks: list[int] = []
    for w, (_, r) in zip(weights, valid_cells):
        seq = r.get("matched_ranks_list") or []
        cell_t = max(1, int(r["trials"]))
        target_k = int(round(w * n_synth * (len(seq) / cell_t)))
        if seq and target_k > 0:
            if len(seq) <= target_k:
                reps, rem = divmod(target_k, len(seq))
                weighted_ranks.extend(seq * reps + seq[:rem])
            else:
                step = len(seq) / target_k
                weighted_ranks.extend(seq[int(i * step)] for i in range(target_k))

    return {
        "trials": n_synth,
        "year": int(valid_cells[0][1].get("year", 2027)),
        "matches": int(round(w_match * n_synth)),
        "match_probability": w_match,
        "average_interviews": w_int,
        "average_matched_rank": w_rank,
        "matched_programs": w_matched_progs,
        "interviewed_programs": w_int_progs,
        "matched_ranks_list": weighted_ranks,
        "calibration_mode": False,
        "config_hash": "posterior_weighted",
    }