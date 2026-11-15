"""
Interview selection and ranking logic.
"""

import random

from src.applicant import Applicant
from src.program import Program
from src.config import SimulationConfig


def select_interviewees(
    program: Program,
    applicants: dict[int, Applicant],
    config: SimulationConfig,
) -> None:
    """
    Selects interviewees using
    applicant strength plus noise.
    """

    applicant_scores = []

    for applicant_id in program.applicants:

        strength = applicants[
            applicant_id
        ].strength

        score = (
            strength
            + random.gauss(
                0,
                config.screening_noise_std,
            )
        )

        applicant_scores.append(
            (
                applicant_id,
                score,
            )
        )

    applicant_scores.sort(
        key=lambda x: x[1],
        reverse=True,
    )

    base_interviews = (
        config.interviews_per_position
        * program.positions
    )

    interviews_to_offer = round(

        base_interviews

        * random.gauss(
            1.0,
            config.interview_noise_std,
        )
    )

    interviews_to_offer = max(
        1,
        interviews_to_offer,
    )

    program.interviewees = [

        applicant_id

        for applicant_id, _
        in applicant_scores[
            : interviews_to_offer
        ]
    ]


def build_program_rank_list(
    program: Program,
    applicants: dict[int, Applicant],
    config: SimulationConfig,
) -> None:
    """
    Creates the final rank list after
    interviews are completed.
    """

    rankings = []

    for applicant_id in program.interviewees:

        if random.random() > (
            config.program_rank_rate
        ):
            continue

        strength = applicants[
            applicant_id
        ].strength

        score = (
            strength
            + random.gauss(
                0,
                config.ranking_noise_std,
            )
        )

        rankings.append(
            (
                applicant_id,
                score,
            )
        )

    rankings.sort(
        key=lambda x: x[1],
        reverse=True,
    )

    program.ranked_applicants = [

        applicant_id

        for applicant_id, _
        in rankings
    ]

    program.build_rank_lookup()


def conduct_interviews(
    applicants: dict[int, Applicant],
    programs: dict[int, Program],
    config: SimulationConfig,
) -> None:
    """
    Complete interview cycle.
    """

    for program in programs.values():

        if len(program.applicants) == 0:
            continue

        select_interviewees(
            program,
            applicants,
            config,
        )

        build_program_rank_list(
            program,
            applicants,
            config,
        )


def count_interviews_received(
    applicant_id: int,
    programs: dict[int, Program],
) -> int:

    count = 0

    for program in programs.values():

        if applicant_id in program.interviewees:
            count += 1

    return count