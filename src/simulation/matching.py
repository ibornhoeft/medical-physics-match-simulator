from src.models.applicant import Applicant
from src.models.program import Program


def run_matching(
    applicants: dict[int, Applicant],
    programs: dict[int, Program],
):

    unmatched = list(
        applicants.keys()
    )

    while unmatched:

        applicant_id = unmatched.pop(0)

        applicant = applicants[
            applicant_id
        ]

        program_id = (
            applicant.next_program()
        )

        if program_id is None:
            continue

        program = programs[
            program_id
        ]

        if applicant_id not in program.applicant_ranks:
            unmatched.append(applicant_id)
            continue

        if (
            len(
                program.matched_applicants
            )
            < program.positions
        ):

            program.matched_applicants.append(
                applicant_id
            )

            applicant.matched_program = (
                program_id
            )

            continue

        weakest_current = max(

            program.matched_applicants,

            key=lambda aid:
            program.applicant_ranks[
                aid
            ]
        )

        if (
            program.applicant_ranks[
                applicant_id
            ]
            <
            program.applicant_ranks[
                weakest_current
            ]
        ):

            program.matched_applicants.remove(
                weakest_current
            )

            program.matched_applicants.append(
                applicant_id
            )

            applicants[
                weakest_current
            ].matched_program = None

            unmatched.append(
                weakest_current
            )

            applicant.matched_program = (
                program_id
            )

        else:

            unmatched.append(
                applicant_id
            )