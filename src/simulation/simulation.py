"""
simulation.py

Fast Monte Carlo simulation driver with vectorized synthetic applicant preferences
and paired Common Random Numbers support for ROL comparisons.
"""

from copy import deepcopy
import random
import numpy as np

from src.analysis.calibration_metrics import compute_calibration_metrics
from src.data.applicant_loader import load_applicant_preferences
from src.data.program_loader import load_programs
from src.models.applicant import Applicant
from src.models.program import Program
from src.simulation.interview import conduct_interviews, count_interviews_received
from src.simulation.matching import run_matching
from src.simulation.personal_applicant import (
    apply_personal_ranking, get_confirmed_invite_engine_ids, get_matched_rank, submit_personal_applications,
)
from src.simulation.preference_generation import generate_strength

def submit_applications(applicants: dict[int, Applicant], programs: dict[int, Program], config) -> None:
    prog_list = list(programs.values())
    if not prog_list:
        return
    base_des = np.array([p.desirability for p in prog_list], dtype=np.float64)
    phd_req = np.array([bool(getattr(p, "phd_required", False)) for p in prog_list], dtype=bool)
    eng_ids = np.array([p.id for p in prog_list], dtype=np.int64)

    syn_apps = [a for a in applicants.values() if not (a.id == 0 and a.preference_noise_std == 0.0)]
    if not syn_apps:
        return

    stds = np.array([a.preference_noise_std for a in syn_apps], dtype=np.float64)[:, None]
    scores = base_des[None, :] + np.random.normal(0.0, 1.0, size=(len(syn_apps), len(prog_list))) * stds
    no_phd_mask = np.array([not a.has_phd for a in syn_apps], dtype=bool)[:, None] & phd_req[None, :]
    scores[no_phd_mask] = -1e9
    order = np.argsort(-scores, axis=1)

    for idx, app in enumerate(syn_apps):
        max_elig = int(np.sum(~no_phd_mask[idx]))
        if max_elig == 0:
            continue
        if config.application_distribution == "normal":
            n_apply = round(random.gauss(config.avg_applications_per_applicant, config.application_count_std))
        elif config.application_distribution == "negative_binomial":
            m, d = float(config.avg_applications_per_applicant), float(config.application_dispersion)
            n_apply = int(np.random.negative_binomial(d, d / (d + m)))
        else:
            raise ValueError("Unknown application distribution.")
        chosen = eng_ids[order[idx, : max(1, min(max_elig, n_apply))]].tolist()
        app.program_affinity = {int(eng_ids[c]): float(scores[idx, c]) for c in range(len(prog_list))}
        app.applied_programs, app.ranked_programs = chosen, chosen.copy()
        for eid in chosen:
            programs[eid].applicants.append(app.id)


def create_applicants(config, personalized: bool = True) -> dict[int, Applicant]:
    applicants = {}
    if personalized:
        r0 = config.research_strength if getattr(config, "use_two_factor_strength", False) else config.applicant_strength
        c0 = config.clinical_strength if getattr(config, "use_two_factor_strength", False) else config.applicant_strength
        applicants[0] = Applicant(id=0, strength=config.applicant_strength, preference_noise_std=0.0, has_phd=True, research_strength=r0, clinical_strength=c0)
        syn_ids = range(1, config.num_applicants)
    else:
        syn_ids = range(1, config.num_applicants + 1)
    for app_id in syn_ids:
        applicants[app_id] = Applicant(
            id=app_id, strength=generate_strength(),
            preference_noise_std=random.uniform(config.preference_noise_min, config.preference_noise_max),
            has_phd=(random.random() < config.phd_applicant_rate),
            research_strength=generate_strength(), clinical_strength=generate_strength(),
        )
    return applicants

def remove_unranked_programs(applicants, programs, config=None, personalized: bool = False) -> None:
    base_rate = float(getattr(config, "applicant_rank_rate", 1.0)) if config else 1.0
    rate_std = float(getattr(config, "applicant_rank_rate_std", 0.0)) if config else 0.0
    for app in applicants.values():
        keep_rate = 1.0 if (personalized and app.id == 0) else max(0.0, min(1.0, random.gauss(base_rate, rate_std)))
        app.ranked_programs = [
            eid for eid in app.ranked_programs
            if app.id in programs[eid].ranked_applicants and (keep_rate >= 1.0 or random.random() <= keep_rate)
        ]

def _extract_user_outcome(applicants: dict, programs: dict, prefs: dict | None, personalized: bool) -> dict:
    user_app = applicants.get(0)
    matched_pid = programs[user_app.matched_program].program_id if (user_app and user_app.matched_program is not None) else None
    return {
        "matched": matched_pid is not None, "matched_program": matched_pid,
        "matched_rank": get_matched_rank(matched_pid, prefs) if personalized else None,
        "interviews": count_interviews_received(0, programs),
        "interviewed_programs": [p.program_id for p in programs.values() if 0 in p.interviewees],
    }

def run_single_simulation(
    config, diagnostics: bool = False, preferences: dict | None = None,
    personalized: bool = False, run_validation: bool = False,
) -> dict:
    programs = load_programs(year=config.year, config=config)
    if config.use_desirability_noise:
        for p in programs.values():
            p.desirability = max(0.01, min(1.0, p.desirability + random.gauss(0, getattr(p, "desirability_std", config.default_desirability_std))))

    applicants = create_applicants(config, personalized=personalized)
    if not personalized:
        applicants.pop(0, None)
    elif preferences is None:
        preferences = load_applicant_preferences()

    cond = bool(getattr(config, "condition_on_outcomes", True)) and personalized
    submit_applications(applicants, programs, config)
    if personalized:
        submit_personal_applications(applicants, programs, preferences, condition_on_outcomes=cond)
    confirmed = get_confirmed_invite_engine_ids(programs, preferences, cond)
    conduct_interviews(applicants, programs, config, confirmed_invites=confirmed)
    remove_unranked_programs(applicants, programs, config=config, personalized=personalized)
    if personalized:
        apply_personal_ranking(applicants, programs, preferences, condition_on_outcomes=cond)
    run_matching(applicants, programs)

    cal = compute_calibration_metrics(applicants, programs, year=min(config.year, 2026), exclude_applicant_zero=personalized) if run_validation else None
    out = _extract_user_outcome(applicants, programs, preferences, personalized)
    out["calibration_metrics"] = cal
    out["program_app_counts"] = {p.name: len(p.applicants) for p in programs.values()}
    return out

def run_paired_simulation(config, base_prefs: dict, wi_prefs: dict) -> tuple[dict, dict]:
    programs = load_programs(year=config.year, config=config)
    if config.use_desirability_noise:
        for p in programs.values():
            p.desirability = max(0.01, min(1.0, p.desirability + random.gauss(0, getattr(p, "desirability_std", config.default_desirability_std))))

    cond = bool(getattr(config, "condition_on_outcomes", True))
    applicants = create_applicants(config, personalized=True)
    submit_applications(applicants, programs, config)
    union_prefs = {**base_prefs, "ranking": list(dict.fromkeys(list(base_prefs.get("ranking", [])) + list(wi_prefs.get("ranking", []))))}
    submit_personal_applications(applicants, programs, union_prefs, condition_on_outcomes=cond)
    confirmed = get_confirmed_invite_engine_ids(programs, union_prefs, cond)
    conduct_interviews(applicants, programs, config, confirmed_invites=confirmed)
    remove_unranked_programs(applicants, programs, config=config, personalized=True)

    # Snapshot lightweight matching state instead of deepcopying full objects
    saved_app_ranks = {aid: list(a.ranked_programs) for aid, a in applicants.items()}
    saved_prog_ranks = {pid: list(p.ranked_applicants) for pid, p in programs.items()}

    apply_personal_ranking(applicants, programs, base_prefs, condition_on_outcomes=cond)
    run_matching(applicants, programs)
    res_a = _extract_user_outcome(applicants, programs, base_prefs, True)

    # Restore state for What-If ROL
    for aid, a in applicants.items():
        a.ranked_programs = list(saved_app_ranks[aid])
        a.matched_program = None
        a.current_proposal_index = 0
    for pid, p in programs.items():
        p.ranked_applicants = list(saved_prog_ranks[pid])
        p.matched_applicants = []

    apply_personal_ranking(applicants, programs, wi_prefs, condition_on_outcomes=cond)
    run_matching(applicants, programs)
    res_b = _extract_user_outcome(applicants, programs, wi_prefs, True)
    return res_a, res_b