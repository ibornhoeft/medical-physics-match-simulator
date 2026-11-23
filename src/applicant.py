from dataclasses import dataclass, field


@dataclass
class Applicant:
    id: int
    strength: float
    preference_noise_std: float = 0.0
    has_phd: bool = False

    applied_programs: list[int] = field(
        default_factory=list
    )

    program_affinity: dict[int, float] = field(
        default_factory=dict
    )

    ranked_programs: list[int] = field(default_factory=list)

    current_proposal_index: int = 0

    matched_program: int | None = None

    def next_program(self) -> int | None:
        if self.current_proposal_index >= len(self.ranked_programs):
            return None

        program = self.ranked_programs[self.current_proposal_index]

        self.current_proposal_index += 1

        return program