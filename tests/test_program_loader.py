from src.data.program_loader import (
    load_programs,
)


programs = load_programs()

for program in list(
    programs.values()
)[:20]:

    print(
        program.name
    )

    print(
        program.positions
    )

    print(
        round(
            program.desirability,
            3,
        )
    )

    print()