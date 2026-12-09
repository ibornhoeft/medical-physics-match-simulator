"""
personal_applicant.py

Applies Applicant 0's personal application and rank-order list (keyed by permanent program_id).
"""


def submit_personal_applications(applicants, programs, preferences) -> None:
    applicant = applicants.get(0)
    if applicant is None:
        return

    for program in programs.values():
        if applicant.id in program.applicants:
            program.applicants.remove(applicant.id)

    ranked_ids = set(preferences.get("ranking", []))
    ranking = [
        engine_id
        for engine_id, program in programs.items()
        if program.program_id in ranked_ids
    ]

    applicant.applied_programs = ranking.copy()
    applicant.ranked_programs = ranking.copy()
    for engine_id in ranking:
        programs[engine_id].applicants.append(applicant.id)


def apply_personal_ranking(applicants, programs, preferences) -> None:
    applicant = applicants.get(0)
    if applicant is None:
        return

    pid_to_engine_id = {
        program.program_id: engine_id
        for engine_id, program in programs.items()
    }
    final_ranking = [
        pid_to_engine_id[pid]
        for pid in preferences.get("ranking", [])
        if pid in pid_to_engine_id and pid_to_engine_id[pid] in applicant.ranked_programs
    ]
    applicant.ranked_programs = final_ranking


def get_matched_rank(matched_program_id: int | None, preferences: dict | None) -> int | None:
    if matched_program_id is None or preferences is None:
        return None
    try:
        return preferences["ranking"].index(matched_program_id) + 1
    except ValueError:
        return None