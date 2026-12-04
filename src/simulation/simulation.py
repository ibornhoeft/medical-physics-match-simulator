"""
Primary simulation driver.
"""

import random
import time
import numpy as np

from functools import lru_cache

from src.models.applicant import Applicant
from src.models.program import Program
from src.simulation.matching import run_matching
from src.simulation.interview import (
    conduct_interviews,
    count_interviews_received,
)
from src.simulation.preference_generation import (
    generate_strength,
)
from src.analysis.diagnostics import (
    summarize_programs,
    summarize_applicant,
    summarize_market,
)
from src.data.program_loader import load_programs
from src.data.applicant_loader import load_applicant_preferences
from src.analysis.calibration_metrics import compute_calibration_metrics


def submit_personal_applications(
    applicants,
    programs,
    preferences,
):
    """
    Applicant 0 applies to every
    program present in the ranking list.
    """

    applicant = applicants.get(0)
    if applicant is None:
        return

    for program in programs.values():
        if applicant.id in program.applicants:
            program.applicants.remove(applicant.id)

    ranking = []
    ranked_names = preferences.get("ranking", [])

    for program_id, program in programs.items():
        if program.name in ranked_names:
            ranking.append(program_id)

    applicant.applied_programs = ranking.copy()
    applicant.ranked_programs = ranking.copy()

    for program_id in ranking:
        programs[program_id].applicants.append(applicant.id)


def apply_personal_ranking(
    applicants,
    programs,
    preferences,
):
    """
    Replace Applicant 0's simulated rankings
    with their actual ranking list, keeping
    only programs that interviewed them.
    """

    applicant = applicants.get(0)
    if applicant is None:
        return

    ranked_names = preferences.get("ranking", [])

    name_to_program = {
        program.name: program_id
        for program_id, program in programs.items()
    }

    final_ranking = []

    for name in ranked_names:
        if name not in name_to_program:
            continue

        program_id = name_to_program[name]

        if program_id in applicant.ranked_programs:
            final_ranking.append(program_id)

    applicant.ranked_programs = final_ranking


def applicant_program_preferences(
    applicant,
    programs,
):
    """
    Applicants generally prefer more desirable programs,
    but vary in how strongly they care about desirability.
    Enforces PhD-only eligibility.
    """

    scored_programs = []

    for program in programs.values():
        if (
            getattr(program, "phd_required", False)
            and not applicant.has_phd
        ):
            continue

        score = (
            program.desirability
            + random.gauss(
                0,
                applicant.preference_noise_std,
            )
        )

        scored_programs.append((program.id, score))

    scored_programs.sort(
        key=lambda pair: pair[1],
        reverse=True,
    )

    return [
        program_id
        for program_id, _ in scored_programs
    ]


@lru_cache(maxsize=32)
def _cached_calibrated_draw_mean(
    target_mean: float,
    num_applicants: int,
    phd_rate: float,
    total_programs: int,
    phd_only_programs: int,
    dist_name: str,
    std_val: float,
    dispersion: float,
) -> float:
    non_phd_eligible = max(1, total_programs - phd_only_programs)
    n_phd = int(round(num_applicants * phd_rate))
    n_non_phd = max(0, num_applicants - n_phd)
    sample_caps = np.array(
        [total_programs] * n_phd + [non_phd_eligible] * n_non_phd,
        dtype=int,
    )
    if len(sample_caps) == 0:
        return target_mean

    max_possible = float(sample_caps.mean())
    target = min(float(target_mean), max_possible)

    low, high = 0.5, max(target * 2.5, 120.0)
    rng = np.random.default_rng(42)

    for _ in range(20):
        mid = 0.5 * (low + high)
        if dist_name == "normal":
            draws = np.rint(rng.normal(mid, std_val, size=len(sample_caps))).astype(int)
        else:
            p = dispersion / (dispersion + mid)
            draws = rng.negative_binomial(dispersion, p, size=len(sample_caps))
        clamped = np.clip(draws, 1, sample_caps)
        if float(clamped.mean()) < target:
            low = mid
        else:
            high = mid

    return 0.5 * (low + high)


def submit_applications(
    applicants,
    programs,
    config,
):
    """
    Applicants submit applications according to the configured distribution
    and PhD-only eligibility.
    """
    for applicant in applicants.values():
        ranking = applicant_program_preferences(applicant, programs)
        max_eligible = max(1, len(ranking))

        if config.application_distribution == "normal":
            number_to_apply = round(
                random.gauss(
                    config.avg_applications_per_applicant,
                    config.application_count_std,
                )
            )
        elif config.application_distribution == "negative_binomial":
            mean_val = float(config.avg_applications_per_applicant)
            dispersion = float(config.application_dispersion)
            p = dispersion / (dispersion + mean_val)
            number_to_apply = int(
                np.random.negative_binomial(dispersion, p)
            )
        else:
            raise ValueError("Unknown application distribution.")

        number_to_apply = max(1, min(max_eligible, number_to_apply))
        chosen = ranking[:number_to_apply]

        applicant.applied_programs = chosen.copy()
        applicant.ranked_programs = chosen.copy()

        for program_id in chosen:
            programs[program_id].applicants.append(applicant.id)


def create_applicants(config, personalized: bool = True):
    """
    Creates the applicant pool. When personalized=True, Applicant 0 represents
    the user and is included in the N total applicants. When personalized=False
    (calibration mode), exactly N synthetic applicants (IDs 1..N) are created.
    """
    applicants = {}

    if personalized:
        if getattr(config, "use_two_factor_strength", False):
            r0 = config.research_strength
            c0 = config.clinical_strength
        else:
            r0 = config.applicant_strength
            c0 = config.applicant_strength

        applicants[0] = Applicant(
            id=0,
            strength=config.applicant_strength,
            preference_noise_std=0.0,
            has_phd=True,
            research_strength=r0,
            clinical_strength=c0,
        )
        synthetic_ids = range(1, config.num_applicants)
    else:
        synthetic_ids = range(1, config.num_applicants + 1)

    for applicant_id in synthetic_ids:
        base_s = generate_strength()
        applicants[applicant_id] = Applicant(
            id=applicant_id,
            strength=base_s,
            preference_noise_std=random.uniform(
                config.preference_noise_min,
                config.preference_noise_max,
            ),
            has_phd=(random.random() < config.phd_applicant_rate),
            research_strength=generate_strength(),
            clinical_strength=generate_strength(),
        )

    return applicants


def remove_unranked_programs(
    applicants,
    programs,
    config=None,
    personalized: bool = False,
):
    """
    Keep programs that ranked the applicant, applying noisy applicant-side
    selectivity (applicant_rank_rate) to simulated applicants.
    """
    base_rate = float(getattr(config, "applicant_rank_rate", 1.0)) if config else 1.0
    rate_std = float(getattr(config, "applicant_rank_rate_std", 0.0)) if config else 0.0

    for applicant in applicants.values():
        # Preserve exact user rank list when personalized=True
        if personalized and applicant.id == 0:
            app_keep_rate = 1.0
        else:
            app_keep_rate = max(0.0, min(1.0, random.gauss(base_rate, rate_std)))

        valid_programs = [
            program_id
            for program_id in applicant.ranked_programs
            if applicant.id in programs[program_id].ranked_applicants
            and (app_keep_rate >= 1.0 or random.random() <= app_keep_rate)
        ]
        applicant.ranked_programs = valid_programs


def get_matched_rank(
    matched_program_name,
    preferences,
):
    """
    Returns 1-based rank of the matched program
    in the user's ranking list.
    """

    if matched_program_name is None or preferences is None:
        return None

    try:
        return preferences["ranking"].index(matched_program_name) + 1
    except ValueError:
        return None


def run_single_simulation(
    config,
    diagnostics=False,
    preferences=None,
    personalized=False,
    run_validation=False,
):
    timings = {}

    start = time.perf_counter()

    programs = load_programs(
        year=config.year,
        config=config,
    )

    if config.use_desirability_noise:
        for program in programs.values():
            std = getattr(
                program,
                "desirability_std",
                config.default_desirability_std,
            )
            program.desirability = max(
                0.01,
                min(1.0, program.desirability + random.gauss(0, std)),
            )

    timings["load_programs"] = time.perf_counter() - start

    start = time.perf_counter()
    applicants = create_applicants(config, personalized=personalized)

    if not personalized:
        applicants.pop(0, None)

    if personalized and preferences is None:
        preferences = load_applicant_preferences()

    timings["create_applicants"] = time.perf_counter() - start

    start = time.perf_counter()
    submit_applications(
        applicants,
        programs,
        config,
    )

    if personalized:
        submit_personal_applications(
            applicants,
            programs,
            preferences,
        )

    timings["submit_applications"] = time.perf_counter() - start

    start = time.perf_counter()
    conduct_interviews(
        applicants,
        programs,
        config,
    )
    timings["conduct_interviews"] = time.perf_counter() - start

    start = time.perf_counter()
    remove_unranked_programs(
        applicants,
        programs,
        config=config,
        personalized=personalized,
    )

    if personalized:
        apply_personal_ranking(
            applicants,
            programs,
            preferences,
        )

    timings["remove_unranked_programs"] = time.perf_counter() - start

    start = time.perf_counter()
    run_matching(
        applicants,
        programs,
    )

    calibration_metrics = None
    if run_validation:
        calibration_metrics = compute_calibration_metrics(
            applicants,
            programs,
            year=min(config.year, 2026),
            exclude_applicant_zero=personalized,
        )

    timings["run_matching"] = time.perf_counter() - start

    if diagnostics:
        print("\nTiming Summary\n")
        for name, value in timings.items():
            print(f"{name}: {value:.4f} s")
        print()
        summarize_programs(programs)
        summarize_applicant(0, applicants, programs)
        summarize_market(applicants, programs)

    user_applicant = applicants.get(0)

    matched_program_name = None
    if user_applicant is not None and user_applicant.matched_program is not None:
        matched_program_name = programs[user_applicant.matched_program].name

    matched_rank = None
    if personalized:
        matched_rank = get_matched_rank(
            matched_program_name,
            preferences,
        )

    interviewed_programs = [
        program.name
        for program in programs.values()
        if 0 in program.interviewees
    ]

    return {
        "matched": (
            user_applicant is not None
            and user_applicant.matched_program is not None
        ),
        "matched_program": matched_program_name,
        "matched_rank": matched_rank,
        "interviews": count_interviews_received(0, programs),
        "interviewed_programs": interviewed_programs,
        "calibration_metrics": calibration_metrics,
        "program_app_counts": {p.name: len(p.applicants) for p in programs.values()},
    }