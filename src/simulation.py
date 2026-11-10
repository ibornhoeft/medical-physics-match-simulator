"""
Primary simulation driver.
"""

import random, time

from src.applicant import Applicant
from src.program import Program

from src.matching import run_matching

from src.interview import (
    conduct_interviews,
    count_interviews_received,
)

from src.preference_generation import (
    generate_strength,
    generate_application_list,
)

from src.diagnostics import (
    summarize_programs,
    summarize_applicant,
    summarize_market,
)

from src.program_loader import (
    load_programs,
)

from src.applicant_loader import (
    load_applicant_preferences,
)

def submit_personal_applications(
    applicants,
    programs,
    preferences,
):
    """
    Applicant 0 uses the applications
    listed in ian_preferences.json.
    """

    applicant = applicants[0]

    #
    # Remove Applicant 0 from
    # any simulated applications.
    #

    for program in programs.values():

        if applicant.id in program.applicants:

            program.applicants.remove(
                applicant.id
            )

    ranking = []

    for (
        program_id,
        program,
    ) in programs.items():

        if (
            program.name
            in preferences[
                "applications"
            ]
        ):

            ranking.append(
                program_id
            )

    applicant.applied_programs = (
        ranking.copy()
    )

    applicant.ranked_programs = (
        ranking.copy()
    )

    for program_id in ranking:

        programs[
            program_id
        ].applicants.append(
            applicant.id
        )

def generate_programs(config):

    programs = {}

    for program_id in range(
        config.num_programs
    ):

        desirability = random.uniform(
            config.program_desirability_min,
            config.program_desirability_max,
        )

        program = Program(
            id=program_id,
            desirability=desirability,
            positions=config.positions_per_program,
        )

        programs[program_id] = program

    return programs

def apply_personal_ranking(
    applicants,
    programs,
    preferences,
):
    """
    Replace Ian's simulated rankings
    with his actual ranking list.

    Only keep programs that:

        1. Were ranked by Ian.

        2. Interviewed Ian.
    """

    applicant = applicants[0]

    ranked_names = (
        preferences["ranking"]
    )

    name_to_program = {}

    for program_id, program in (
        programs.items()
    ):

        name_to_program[
            program.name
        ] = program_id

    final_ranking = []

    for name in ranked_names:

        if (
            name
            not in name_to_program
        ):
            continue

        program_id = (
            name_to_program[name]
        )

        if (
            program_id
            in applicant.ranked_programs
        ):

            final_ranking.append(
                program_id
            )

    applicant.ranked_programs = (
        final_ranking
    )

def applicant_program_preferences(
    applicant,
    programs,
):
    """
    Applicants generally prefer more
    desirable programs, but vary in
    how strongly they care about
    desirability.
    """

    scored_programs = []

    for program in programs.values():

        score = (
            program.desirability
            + random.gauss(
                0,
                applicant.preference_noise_std,
            )
        )

        scored_programs.append(
            (
                program.id,
                score,
            )
        )

    scored_programs.sort(
        key=lambda x: x[1],
        reverse=True,
    )

    return [
        program_id
        for program_id, _
        in scored_programs
    ]

def submit_applications(
    applicants,
    programs,
    config,
    preferences=None,
):
    """
    Applicants submit applications.
    """

    for applicant in applicants.values():

        #
        # Generic simulation:
        #
        # Everyone submits a limited
        # number of applications.
        #

        if applicant.id == 0:

            number_to_apply = (
                config.programs_applied_to
            )

        else:

            number_to_apply = (
                config.avg_applications_per_applicant
            )

        #
        # Rank all programs by preference.
        #

        ranking = applicant_program_preferences(
            applicant,
            programs,
        )

        #
        # Only apply to the first N programs.
        #

        ranking = ranking[
            : number_to_apply
        ]

        applicant.applied_programs = (
            ranking.copy()
        )

        applicant.ranked_programs = (
            ranking.copy()
        )

        for program_id in ranking:

            programs[
                program_id
            ].applicants.append(
                applicant.id
            )
            
def create_applicants(
    config,
):
    """
    Applicant 0 is 'you'.
    """

    applicants = {}

    applicants[0] = Applicant(
        id=0,
        strength=config.applicant_strength,
        preference_noise_std=0.3,
    )

    for applicant_id in range(
        1,
        config.num_applicants,
    ):

        applicants[applicant_id] = Applicant(
            id=applicant_id,
            strength=generate_strength(),

            preference_noise_std=random.uniform(
                0.1,
                0.6,
            ),
        )

    return applicants

def remove_unranked_programs(
    applicants,
    programs,
):
    """
    Remove programs that did not
    interview an applicant.

    Applicants cannot match at a
    program that did not rank them.
    """

    for applicant in applicants.values():

        valid_programs = []

        for program_id in applicant.ranked_programs:

            if (
                applicant.id
                in programs[
                    program_id
                ].ranked_applicants
            ):
                valid_programs.append(
                    program_id
                )

        applicant.ranked_programs = (
            valid_programs
        )

def run_single_simulation(
    config,
    diagnostics=False,
    preferences=None,
    personalized=False,
):

    timings = {}

    start = time.perf_counter()

    # programs = generate_programs(
    #     config
    # )

    programs = load_programs(
        match_only=config.match_only
    )

    timings["generate_programs"] = (
        time.perf_counter() - start
    )

    start = time.perf_counter()

    applicants = create_applicants(
        config
    )

    preferences = None

    if personalized:

        preferences = (
            load_applicant_preferences()
        )

    timings["create_applicants"] = (
        time.perf_counter() - start
    )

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

    if diagnostics:

        print()

        print(
            "Ian applications:",
            len(
                applicants[0].applied_programs
            )
        )

        print(
            "Ian rankings:",
            len(
                applicants[0].ranked_programs
            )
        )

        print()

    timings["submit_applications"] = (
        time.perf_counter() - start
    )

    start = time.perf_counter()

    conduct_interviews(
        applicants,
        programs,
        config,
    )

    timings["conduct_interviews"] = (
        time.perf_counter() - start
    )

    start = time.perf_counter()

    remove_unranked_programs(
        applicants,
        programs,
    )

    if personalized:

        apply_personal_ranking(
            applicants,
            programs,
            preferences,
        )

    timings["remove_unranked_programs"] = (
        time.perf_counter() - start
    )

    start = time.perf_counter()

    run_matching(
        applicants,
        programs,
    )

    timings["run_matching"] = (
        time.perf_counter() - start
    )

    if diagnostics:

        print()
        print("Timing Summary")
        print()

        for name, value in timings.items():

            print(
                f"{name}: "
                f"{value:.4f} s"
            )

        print()

        summarize_programs(programs)

        summarize_applicant(
            0,
            applicants,
            programs,
        )

        summarize_market(
            applicants,
            programs,
        )

    matched_program_name = None

    if (
        applicants[0].matched_program
        is not None
    ):

        matched_program_name = (
            programs[
                applicants[0].matched_program
            ].name
        )

    return {

        "matched": (
            applicants[0].matched_program
            is not None
        ),

        "matched_program":
            matched_program_name,

        "interviews":
            count_interviews_received(
                0,
                programs,
            ),
    }