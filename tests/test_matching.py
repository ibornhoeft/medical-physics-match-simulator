from src.models.applicant import Applicant
from src.models.program import Program
from src.simulation.matching import run_matching


def test_single_match():
    applicant = Applicant(
        id=0,
        strength=1.0,
    )
    applicant.ranked_programs = [0]

    program = Program(
        id=0,
        desirability=0.5,
        positions=1,
    )
    program.ranked_applicants = [0]
    program.build_rank_lookup()

    run_matching({0: applicant}, {0: program})

    assert applicant.matched_program == 0
    assert program.matched_applicants == [0]