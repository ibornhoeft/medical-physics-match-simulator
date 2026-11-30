from dataclasses import dataclass, field


@dataclass
class Program:
    """
    Represents a residency program.
    """

    id: int

    desirability: float

    positions: int = 1

    applicants: list[int] = field(
        default_factory=list
    )

    interviewees: list[int] = field(
        default_factory=list
    )

    ranked_applicants: list[int] = field(
        default_factory=list
    )

    matched_applicants: list[int] = field(
        default_factory=list
    )

    applicant_ranks: dict[int, int] = field(
        default_factory=dict
    )

    def build_rank_lookup(self) -> None:
        """
        Builds a fast lookup table:

        applicant_id -> rank
        """

        self.applicant_ranks = {
            applicant_id: rank
            for rank, applicant_id
            in enumerate(self.ranked_applicants)
        }

    @property
    def application_count(self) -> int:
        return len(self.applicants)

    @property
    def interview_count(self) -> int:
        return len(self.interviewees)