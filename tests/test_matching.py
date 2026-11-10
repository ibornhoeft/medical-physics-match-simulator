from src.applicant import Applicant
from src.program import Program
from src.matching import run_matching


def test_single_match():

    applicant = Applicant(
        id=0,
        strength=1.0,
    )

    applicant.ranked_programs = [0]

    program = Program(
        id=0,
        positions=1,
    )

    program.ranked_applicants = [0]

    program.build_rank_lookup()

    applicants = {0: applicant}

    programs = {0: program}

    run_matching(
        applicants,
        programs,
    )

    assert (
        applicant.matched_program
        == 0
    )