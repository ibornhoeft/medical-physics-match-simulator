from dataclasses import dataclass, field

import math
from statistics import NormalDist

_NORM = NormalDist()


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

    def __init__(
        self,
        id,
        strength,
        preference_noise_std=0.25,
        has_phd=False,
        research_strength=None,
        clinical_strength=None,
    ):
        self.id = id
        self.strength = strength
        self.research_strength = (
            strength if research_strength is None else research_strength
        )
        self.clinical_strength = (
            strength if clinical_strength is None else clinical_strength
        )
        self.preference_noise_std = preference_noise_std
        self.has_phd = has_phd

        self.applied_programs = []
        self.program_affinity = {}
        self.ranked_programs = []
        self.current_proposal_index = 0
        self.matched_program = None


    def effective_strength(self, research_weight=None):
        """
        Compute effective strength percentile for a program with
        research weight w in [0, 1] using variance-preserving
        orthogonal z-score combination.
        """
        if research_weight is None or (
            self.research_strength == self.clinical_strength
        ):
            return self.strength

        w = max(0.0, min(1.0, float(research_weight)))
        p_r = max(0.001, min(0.999, float(self.research_strength)))
        p_c = max(0.001, min(0.999, float(self.clinical_strength)))

        z_r = _NORM.inv_cdf(p_r)
        z_c = _NORM.inv_cdf(p_c)
        z_eff = math.sqrt(w) * z_r + math.sqrt(1.0 - w) * z_c

        return _NORM.cdf(z_eff)