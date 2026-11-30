"""
diagnostics.py

Utilities for printing information about the
state of the simulation so we can determine
whether the model is behaving realistically.
"""

from statistics import mean, median


def summarize_programs(programs):
    """
    Print application and interview statistics.
    """

    application_counts = [
        program.application_count
        for program in programs.values()
    ]

    interview_counts = [
        program.interview_count
        for program in programs.values()
    ]

    interview_rate = []

    for program in programs.values():

        if len(program.applicants) > 0:

            interview_rate.append(
                len(program.interviewees)
                /
                len(program.applicants)
                if len(program.applicants) > 0
                else None
            )

    print(
        "Average interview rate:",
        round(
            (
            mean(interview_rate)
            if len(interview_rate) > 0
            else None
            ),
            3,
        )
    )

    print()
    print("=== PROGRAM STATISTICS ===")
    print()

    print(
        f"Programs: {len(programs)}"
    )

    if application_counts:

        print(
            f"Average applications/program: "
            f"{mean(application_counts):.2f}"
        )

        print(
            f"Median applications/program: "
            f"{median(application_counts):.2f}"
        )

        print(
            f"Minimum applications/program: "
            f"{min(application_counts)}"
        )

        print(
            f"Maximum applications/program: "
            f"{max(application_counts)}"
        )

    if interview_counts:

        print(
            f"Average interviews/program: "
            f"{mean(interview_counts):.2f}"
        )

        print(
            f"Median interviews/program: "
            f"{median(interview_counts):.2f}"
        )

    print()

    total_applications = sum(
        len(program.applicants)
        for program in programs.values()
    )

    print(
        "Average applications/program:",
        total_applications / len(programs)
        if len(programs) > 0
        else None
    )

    interview_rates = []

    for program in programs.values():

        if len(program.applicants) > 0:

            interview_rates.append(
                len(program.interviewees)
                /
                len(program.applicants)
                if len(program.applicants) > 0
                else None
            )

    print(
        "Average interview rate:",
        round(
            (
                mean(interview_rates)
                if len(interview_rates) > 0
                else None
            ),
            3,
        )
    )


def summarize_applicant(
    applicant_id,
    applicants,
    programs,
):
    """
    Show statistics for a specific applicant.
    """

    applicant = applicants[applicant_id]

    interview_count = 0

    for program in programs.values():

        if (
            applicant_id
            in program.interviewees
        ):
            interview_count += 1

    print()
    print("=== APPLICANT SUMMARY ===")
    print()

    print(
        f"Applicant ID: {applicant.id}"
    )

    print(
        f"Strength: {applicant.strength:.3f}"
    )

    print(
        f"Applications Submitted: "
        f"{len(applicant.applied_programs)}"
    )

    print(
        f"Interviews Received: "
        f"{interview_count}"
    )

    print(
        f"Programs Remaining After Interviews: "
        f"{len(applicant.ranked_programs)}"
    )

    print(
        f"Matched Program: "
        f"{applicant.matched_program}"
    )

    print()


def summarize_market(
    applicants,
    programs,
):
    """
    Market-wide statistics.
    """

    total_applications = sum(
        len(program.applicants)
        for program in programs.values()
    )

    total_interviews = sum(
        len(program.interviewees)
        for program in programs.values()
    )

    matched_applicants = sum(
        1
        for applicant
        in applicants.values()
        if applicant.matched_program
        is not None
    )

    print()
    print("=== MARKET SUMMARY ===")
    print()

    print(
        f"Applicants: {len(applicants)}"
    )

    print(
        f"Programs: {len(programs)}"
    )

    print(
        f"Applications Submitted: "
        f"{total_applications}"
    )

    print(
        f"Interviews Conducted: "
        f"{total_interviews}"
    )

    print(
        f"Matched Applicants: "
        f"{matched_applicants}"
    )

    print(
        f"Overall Match Rate: "
        f"{matched_applicants / len(applicants):.3f}"
    )

    print()