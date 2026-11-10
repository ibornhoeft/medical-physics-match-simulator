import random


def generate_strength() -> float:
    return random.random()


def generate_application_list(
    all_program_ids: list[int],
    applications_to_submit: int,
) -> list[int]:

    return random.sample(
        all_program_ids,
        min(
            applications_to_submit,
            len(all_program_ids),
        ),
    )


def random_program_ranking(
    program_ids: list[int]
) -> list[int]:

    ranking = program_ids.copy()

    random.shuffle(ranking)

    return ranking


def rank_applicants_for_program(
    applicant_strengths: dict[int, float],
    noise_std: float = 0.20,
):

    scored = []

    for applicant_id, strength in applicant_strengths.items():

        score = (
            strength
            + random.gauss(
                0,
                noise_std,
            )
        )

        scored.append(
            (
                applicant_id,
                score,
            )
        )

    scored.sort(
        key=lambda x: x[1],
        reverse=True,
    )

    return [
        s[0]
        for s in scored
    ]