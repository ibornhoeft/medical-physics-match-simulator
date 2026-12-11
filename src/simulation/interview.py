"""
Interview selection and ranking logic with per-applicant interview capacity.
"""

import random

from src.models.applicant import Applicant
from src.models.program import Program
from src.models.config import SimulationConfig

ULTRA_RESEARCH_KEYWORDS = (
    "harvard",
    "ut southwestern",
    "texas southwestern",
    "stanford",
    "university of michigan",
    "duke university medical center (therapy) (4",
)

CLINICAL_CENTER_KEYWORDS = (
    "sutter",
    "northwest medical physics",
    "mary bird perkins",
    "willis-knighton",
    "christiana",
)

CLINICAL_ACADEMIC_KEYWORDS = (
    "boston children",
    "columbia",
    "davis- uc davis",
)


def get_base_program_research_weight(program: Program, config: SimulationConfig) -> float:
    """Returns the baseline research weight [0.0, 1.0] for a program."""
    if program.program_id in config.program_weight_overrides:
        return float(config.program_weight_overrides[program.program_id])
    if program.name in config.program_weight_overrides:
        return float(config.program_weight_overrides[program.name])

    name_lower = program.name.lower()
    is_imaging = getattr(program, "track", "").lower() == "imaging"
    phd_required = getattr(program, "phd_required", False)

    if any(k in name_lower for k in ULTRA_RESEARCH_KEYWORDS):
        return config.ultra_research_weight
    if any(k in name_lower for k in CLINICAL_CENTER_KEYWORDS):
        return config.pure_clinical_weight
    if any(k in name_lower for k in CLINICAL_ACADEMIC_KEYWORDS):
        return config.clinical_academic_weight
    if phd_required or is_imaging or "3 year" in name_lower or "4 year" in name_lower:
        return config.research_phd_weight
    return config.balanced_academic_weight


def get_program_research_weight(
    program: Program,
    config: SimulationConfig,
    add_noise: bool = True,
) -> float | None:
    """Returns trial-specific research weight with optional faculty-reviewer noise."""
    if not config.use_two_factor_strength:
        return None

    base_w = get_base_program_research_weight(program, config)
    if add_noise and config.program_weight_noise_std > 0:
        noisy_w = base_w + random.gauss(0.0, config.program_weight_noise_std)
        return max(0.0, min(1.0, noisy_w))
    return base_w


def _score_program_waitlist(
    program: Program,
    applicants: dict[int, Applicant],
    config: SimulationConfig,
) -> tuple[list[int], int]:
    """Returns (ordered_applicant_ids, target_interview_slots) for one program."""
    w_prog = get_program_research_weight(program, config, add_noise=True)

    applicant_scores = []
    for applicant_id in program.applicants:
        eff_strength = applicants[applicant_id].effective_strength(w_prog)
        score = eff_strength + random.gauss(0, config.screening_noise_std)
        applicant_scores.append((applicant_id, score))

    applicant_scores.sort(key=lambda x: x[1], reverse=True)

    slope = float(config.interview_desirability_slope)
    desirability = float(getattr(program, "desirability", 0.50))
    desirability_mult = max(0.50, 1.0 + slope * (desirability - 0.50))

    base_interviews = (
        config.interviews_per_position * desirability_mult * program.positions
    )
    interviews_to_offer = round(
        base_interviews * random.gauss(1.0, config.interview_noise_std)
    )
    interviews_to_offer = max(1, interviews_to_offer)

    ordered_ids = [applicant_id for applicant_id, _ in applicant_scores]
    return ordered_ids, interviews_to_offer


def _applicant_program_priority(
    applicant: Applicant,
    prog_id: int,
    program: Program,
    confirmed_invites: set[int] | None = None,
) -> float:
    """
    Higher score = higher priority when an applicant must drop excess interviews.
    Uses explicit ranked_programs when populated (e.g. personalized user),
    otherwise falls back to program_affinity / desirability.
    """
    if applicant.id == 0 and confirmed_invites and prog_id in confirmed_invites:
        return 10000.0
    if applicant.ranked_programs and prog_id in applicant.ranked_programs:
        return 1000.0 - float(applicant.ranked_programs.index(prog_id))
    if applicant.program_affinity and prog_id in applicant.program_affinity:
        return float(applicant.program_affinity[prog_id])
    return float(getattr(program, "desirability", 0.5))


def build_program_rank_list(
    program: Program,
    applicants: dict[int, Applicant],
    config: SimulationConfig,
) -> None:
    """Creates the final rank list after interviews are completed."""
    w_prog = get_program_research_weight(program, config, add_noise=True)

    rankings = []
    for applicant_id in program.interviewees:
        if random.random() > config.program_rank_rate:
            continue
        eff_strength = applicants[applicant_id].effective_strength(w_prog)
        score = eff_strength + random.gauss(0, config.ranking_noise_std)
        rankings.append((applicant_id, score))

    rankings.sort(key=lambda x: x[1], reverse=True)
    program.ranked_applicants = [applicant_id for applicant_id, _ in rankings]
    program.build_rank_lookup()


def conduct_interviews(
    applicants: dict[int, Applicant],
    programs: dict[int, Program],
    config: SimulationConfig,
    confirmed_invites: set[int] | None = None,
) -> None:
    """
    Complete interview cycle with per-applicant interview cap and waitlist backfill.
    """
    cap = max(1, int(config.max_interviews_per_applicant))

    waitlists: dict[int, list[int]] = {}
    capacities: dict[int, int] = {}
    next_idx: dict[int, int] = {}
    active_offers: dict[int, set[int]] = {}

    for prog_id, program in programs.items():
        program.interviewees = []
        if len(program.applicants) == 0:
            continue
        ordered_ids, target_slots = _score_program_waitlist(program, applicants, config)
        if confirmed_invites and prog_id in confirmed_invites and 0 in ordered_ids:
            ordered_ids = [0] + [aid for aid in ordered_ids if aid != 0]
        waitlists[prog_id] = ordered_ids
        capacities[prog_id] = target_slots
        next_idx[prog_id] = 0
        active_offers[prog_id] = set()

    while True:
        new_offers_made = False
        for prog_id, ordered_ids in waitlists.items():
            needed = capacities[prog_id] - len(active_offers[prog_id])
            while needed > 0 and next_idx[prog_id] < len(ordered_ids):
                cand_id = ordered_ids[next_idx[prog_id]]
                next_idx[prog_id] += 1
                active_offers[prog_id].add(cand_id)
                needed -= 1
                new_offers_made = True

        if not new_offers_made:
            break

        applicant_invites: dict[int, list[int]] = {}
        for prog_id, cand_set in active_offers.items():
            for cand_id in cand_set:
                applicant_invites.setdefault(cand_id, []).append(prog_id)

        any_declined = False
        for cand_id, prog_ids in applicant_invites.items():
            if len(prog_ids) <= cap:
                continue
            app_obj = applicants[cand_id]
            prog_ids.sort(
                key=lambda pid: _applicant_program_priority(
                    app_obj, pid, programs[pid], confirmed_invites
                ),
                reverse=True,
            )
            for pid in prog_ids[cap:]:
                active_offers[pid].remove(cand_id)
                any_declined = True

        if not any_declined:
            break

    for prog_id, program in programs.items():
        if prog_id in active_offers:
            program.interviewees = sorted(active_offers[prog_id])
        if len(program.interviewees) > 0:
            build_program_rank_list(program, applicants, config)
        else:
            program.ranked_applicants = []
            program.build_rank_lookup()


def count_interviews_received(
    applicant_id: int,
    programs: dict[int, Program],
) -> int:
    return sum(
        1 for program in programs.values() if applicant_id in program.interviewees
    )