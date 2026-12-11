"""
personal_applicant.py

Applies Applicant 0's personal application and rank-order list (keyed by permanent program_id),
with optional conditioning on observed interview invites and rejections.
"""

REJECTED_OUTCOMES = {"Rejected", "Rejected Outright", "Ghosted"}


def get_confirmed_invite_engine_ids(programs: dict, preferences: dict | None, condition_on_outcomes: bool) -> set[int]:
    if not condition_on_outcomes or not preferences:
        return set()
    outcomes = {int(k): v for k, v in preferences.get("interview_outcomes", {}).items()}
    ranked_ids = {int(x) for x in preferences.get("ranking", [])}
    return {
        engine_id
        for engine_id, program in programs.items()
        if program.program_id in ranked_ids and outcomes.get(program.program_id) == "Invited"
    }


def _get_blocked_program_ids(preferences: dict | None, condition_on_outcomes: bool) -> set[int]:
    if not condition_on_outcomes or not preferences:
        return set()
    outcomes = {int(k): v for k, v in preferences.get("interview_outcomes", {}).items()}
    return {pid for pid, status in outcomes.items() if status in REJECTED_OUTCOMES}


def submit_personal_applications(applicants, programs, preferences, condition_on_outcomes: bool = True) -> None:
    applicant = applicants.get(0)
    if applicant is None:
        return

    for program in programs.values():
        if applicant.id in program.applicants:
            program.applicants.remove(applicant.id)

    blocked_pids = _get_blocked_program_ids(preferences, condition_on_outcomes)
    ranked_ids = set(preferences.get("ranking", [])) - blocked_pids
    ranking = [
        engine_id
        for engine_id, program in programs.items()
        if program.program_id in ranked_ids
    ]

    applicant.applied_programs = ranking.copy()
    applicant.ranked_programs = ranking.copy()
    for engine_id in ranking:
        programs[engine_id].applicants.append(applicant.id)


def apply_personal_ranking(applicants, programs, preferences, condition_on_outcomes: bool = True) -> None:
    applicant = applicants.get(0)
    if applicant is None:
        return

    blocked_pids = _get_blocked_program_ids(preferences, condition_on_outcomes)
    pid_to_engine_id = {
        program.program_id: engine_id
        for engine_id, program in programs.items()
    }
    final_ranking = [
        pid_to_engine_id[pid]
        for pid in preferences.get("ranking", [])
        if pid not in blocked_pids and pid in pid_to_engine_id and pid_to_engine_id[pid] in applicant.ranked_programs
    ]
    applicant.ranked_programs = final_ranking


def get_matched_rank(matched_program_id: int | None, preferences: dict | None) -> int | None:
    if matched_program_id is None or preferences is None:
        return None
    try:
        return preferences["ranking"].index(matched_program_id) + 1
    except ValueError:
        return None