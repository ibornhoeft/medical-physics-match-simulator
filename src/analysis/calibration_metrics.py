"""
calibration_metrics.py

Market-wide calibration statistics.
"""

import pandas as pd

from statistics import mean

from src.analysis.program_demand_metrics import (
    compute_program_demand_metrics,
)

from src.analysis.program_demand_validation import (
    build_program_demand_validation,
)

from src.analysis.application_distribution_analysis import (
    build_application_distribution_analysis,
)

from src.models.config import SimulationConfig

def compute_calibration_metrics(
    applicants,
    programs,
    year=2027,
    exclude_applicant_zero=True,
):
    if exclude_applicant_zero:

        applicant_pool = {
            applicant_id: applicant
            for applicant_id, applicant
            in applicants.items()
            if applicant_id != 0
        }

    else:

        applicant_pool = applicants

    if not applicant_pool:
        return {
            "num_applicants": 0,
            "num_programs": len(programs),
            "applications_avg": 0.0,
            "applications_min": 0,
            "applications_max": 0,
            "interviews_avg": 0.0,
            "interviews_min": 0,
            "interviews_max": 0,
            "ranked_programs_avg": 0.0,
            "ranked_programs_avg_acceptable": 0.0,
            "ranked_programs_min": 0,
            "ranked_programs_max": 0,
            "match_rate": 0.0,
            "match_rate_acceptable": None,
            "match_rate_ranked_applicants": None,
            "positions_filled": 0,
            "positions_total": sum(p.positions for p in programs.values()),
            "position_fill_rate": None,
            "acceptable_applicants": 0,
            "unique_acceptable_applicants_per_position": None,
            "interviews_per_position": None,
            "rankings_per_position": None,
            "applicants_ranked_per_position": None,
            "applicant_rankings_avg": 0.0,
            "applicant_rankings_min": 0,
            "applicant_rankings_max": 0,
            "application_counts": [],
            "interview_counts": [],
            "ranked_program_counts": [],
            "matched_flags": [],
            "applications_per_program": {},
            "applications_received_per_position": None,
            "program_applications": pd.DataFrame(),
            "program_demand_df": pd.DataFrame(),
            "validation_year": year,
            "program_demand_validation_df": pd.DataFrame(),
            "error_summary": {},
            "overall_error": 0.0,
            "group_validation_df": pd.DataFrame(),
            "application_distribution_analysis": {"datasets": {}, "summary": {}},
        }

    application_counts = [
        len(
            applicant.applied_programs
        )
        for applicant
        in applicant_pool.values()
    ]

    interview_counts = []

    ranked_program_counts = []

    matched_count = 0

    total_positions = sum(
        program.positions
        for program
        in programs.values()
    )

    filled_positions = 0

    for applicant in applicant_pool.values():

        interview_count = sum(
            1
            for program
            in programs.values()
            if applicant.id
            in program.interviewees
        )

        interview_counts.append(
            interview_count
        )

        ranked_program_counts.append(
            len(
                applicant.ranked_programs
            )
        )

        if (
            applicant.matched_program
            is not None
        ):
            matched_count += 1

    for program in programs.values():

        filled_positions += len(
            program.matched_applicants
        )

    nonzero_rankings = [
        count
        for count in ranked_program_counts
        if count > 0
    ]

    acceptable_applicants = sum(
                        1
                        for applicant
                        in applicant_pool.values()
                        if len(
                            applicant.ranked_programs
                        ) > 0
                    )

    applicant_rank_counts = [
        len(
            applicant.ranked_programs
        )
        for applicant
        in applicant_pool.values()
    ]

    applicants_with_rank_lists = [
        applicant
        for applicant
        in applicant_pool.values()
        if len(
            applicant.ranked_programs
        ) > 0
    ]

    matched_ranked_applicants = sum(
        1
        for applicant
        in applicants_with_rank_lists
        if applicant.matched_program
        is not None
    )

    applications_per_program = {
        program.name: len(
            program.applicants
        )
        for program
        in programs.values()
    }

    program_demand = (
        compute_program_demand_metrics(
            programs
        )
    )

    validation_year = year

    if year <= 2026:
        demand_validation = build_program_demand_validation(
            programs,
            year=year,
        )
    else:
        demand_validation = {
            "program_demand_validation_df": pd.DataFrame(),
            "error_summary": {},
            "overall_error": 0.0,
            "group_validation_df": pd.DataFrame(),
        }

    distribution_analysis = (
        build_application_distribution_analysis(
            programs
        )
    )

    # print(
    #     "Distribution analysis generated:",
    #     distribution_analysis.keys()
    # )

    result = {
        "num_applicants":
            len(applicant_pool),

        "num_programs":
            len(programs),

        "applications_avg":
            mean(
                application_counts
            ),

        "applications_min":
            min(
                application_counts
            ),

        "applications_max":
            max(
                application_counts
            ),

        "interviews_avg":
            mean(
                interview_counts
            ),

        "interviews_min":
            min(interview_counts),

        "interviews_max":
            max(interview_counts),

        "ranked_programs_avg":
            mean(
                ranked_program_counts
            ),

        "ranked_programs_avg_acceptable":
            mean(
                nonzero_rankings
            )
            if len(nonzero_rankings) >0
            else 0,

        "ranked_programs_min":
            min(ranked_program_counts),

        "ranked_programs_max":
            max(ranked_program_counts),

        "match_rate":
            matched_count
            / len(applicant_pool),

        "match_rate_acceptable":
            (
                matched_count
                / acceptable_applicants
                if acceptable_applicants > 0
                else None
            ),

        "match_rate_ranked_applicants":
            (
                matched_ranked_applicants
                / len(
                    applicants_with_rank_lists
                )
                if applicants_with_rank_lists
                else None
            ),

        "positions_filled":
            filled_positions,

        "positions_total":
            total_positions,

        "position_fill_rate":
            (
                filled_positions
                / total_positions
                if total_positions > 0
                else None
            ),

        "acceptable_applicants":
            acceptable_applicants,

        "unique_acceptable_applicants_per_position":
            (
                sum(
                    1
                    for applicant
                    in applicant_pool.values()
                    if len(
                        applicant.ranked_programs
                    ) > 0
                )
                / total_positions
                if total_positions > 0
                else None
            ),

        "interviews_per_position":
            (
                sum(
                    interview_counts
                )
                / total_positions
                if total_positions > 0
                else None
            ),

        "rankings_per_position":
            (
                sum(
                    ranked_program_counts
                )
                / total_positions
                if total_positions > 0
                else None                
            ),

        "applicants_ranked_per_position":
            (
                sum(
                    len(
                        program.ranked_applicants
                    )
                    for program
                    in programs.values()
                )
                / total_positions
                if total_positions > 0
                else None
            ),

        "applicant_rankings_avg":
            mean(
                applicant_rank_counts
            ),

        "applicant_rankings_min":
            min(
                applicant_rank_counts
            ),

        "applicant_rankings_max":
            max(
                applicant_rank_counts
            ),

        "application_counts":
            application_counts,

        "interview_counts":
            interview_counts,

        "ranked_program_counts":
            ranked_program_counts,

        "matched_flags":
            [
                1
                if applicant.matched_program
                is not None
                else 0
                for applicant
                in applicant_pool.values()
            ],

        "applications_per_program":
            applications_per_program,

        "applications_received_per_position": (
            sum(
                len(program.applicants)
                for program in programs.values()
                if len(program.applicants) > 0
            )
            / sum(
                program.positions
                for program in programs.values()
                if len(program.applicants) > 0
            )
            if any(len(program.applicants) > 0 for program in programs.values())
            else None
        ),

        "program_applications":
            program_demand[
                "program_applications"
            ],

        "program_demand_df":
            demand_validation[
                "program_demand_df"
            ],

        # "program_demand_2020_df":
        #     demand_validation[
        #         "program_demand_2020_df"
        #     ],

        # "validation_year": validation_year,

        # "program_demand_validation_df":
        #     demand_validation.get(
        #         "program_demand_validation_df",
        #         demand_validation.get("program_demand_2020_df"),
        #     ),

        # "error_summary":
        #     demand_validation[
        #         "error_summary"
        #     ],

        # "overall_error":
        #     demand_validation[
        #         "overall_error"
        #     ],

        # "group_validation_df":
        #     demand_validation[
        #         "group_validation_df"
        #     ],

        "validation_year":
            validation_year,

        "program_demand_validation_df":
            demand_validation.get(
                "program_demand_validation_df",
                pd.DataFrame(),
            ),

        "error_summary":
            demand_validation.get(
                "error_summary",
                {},
            ),

        "overall_error":
            demand_validation.get(
                "overall_error",
                0.0,
            ),

        "group_validation_df":
            demand_validation.get(
                "group_validation_df",
                pd.DataFrame(),
            ),

        "application_distribution_analysis":
            distribution_analysis,
            
    }

    # print(
    #     "Calibration keys:",
    #     result.keys()
    # )

    return result


    # return {
    #     "num_applicants":
    #         len(applicant_pool),

    #     "num_programs":
    #         len(programs),

    #     "applications_avg":
    #         mean(
    #             application_counts
    #         ),

    #     "applications_min":
    #         min(
    #             application_counts
    #         ),

    #     "applications_max":
    #         max(
    #             application_counts
    #         ),

    #     "interviews_avg":
    #         mean(
    #             interview_counts
    #         ),

    #     "interviews_min":
    #         min(interview_counts),

    #     "interviews_max":
    #         max(interview_counts),

    #     "ranked_programs_avg":
    #         mean(
    #             ranked_program_counts
    #         ),

    #     "ranked_programs_avg_acceptable":
    #         mean(
    #             nonzero_rankings
    #         )
    #         if len(nonzero_rankings) >0
    #         else 0,

    #     "ranked_programs_min":
    #         min(ranked_program_counts),

    #     "ranked_programs_max":
    #         max(ranked_program_counts),

    #     "match_rate":
    #         matched_count
    #         / len(applicant_pool),

    #     "match_rate_acceptable":
    #         (
    #             matched_count
    #             / acceptable_applicants
    #             if acceptable_applicants > 0
    #             else None
    #         ),

    #     "match_rate_ranked_applicants":
    #         (
    #             matched_ranked_applicants
    #             / len(
    #                 applicants_with_rank_lists
    #             )
    #             if applicants_with_rank_lists
    #             else None
    #         ),

    #     "positions_filled":
    #         filled_positions,

    #     "positions_total":
    #         total_positions,

    #     "position_fill_rate":
    #         (
    #             filled_positions
    #             / total_positions
    #             if total_positions > 0
    #             else None
    #         ),

    #     "acceptable_applicants":
    #         acceptable_applicants,

    #     "unique_acceptable_applicants_per_position":
    #         (
    #             sum(
    #                 1
    #                 for applicant
    #                 in applicant_pool.values()
    #                 if len(
    #                     applicant.ranked_programs
    #                 ) > 0
    #             )
    #             / total_positions
    #             if total_positions > 0
    #             else None
    #         ),

    #     "interviews_per_position":
    #         (
    #             sum(
    #                 interview_counts
    #             )
    #             / total_positions
    #             if total_positions > 0
    #             else None
    #         ),

    #     "rankings_per_position":
    #         (
    #             sum(
    #                 ranked_program_counts
    #             )
    #             / total_positions
    #             if total_positions > 0
    #             else None                
    #         ),

    #     "applicants_ranked_per_position":
    #         (
    #             sum(
    #                 len(
    #                     program.ranked_applicants
    #                 )
    #                 for program
    #                 in programs.values()
    #             )
    #             / total_positions
    #             if total_positions > 0
    #             else None
    #         ),

    #     "applicant_rankings_avg":
    #         mean(
    #             applicant_rank_counts
    #         ),

    #     "applicant_rankings_min":
    #         min(
    #             applicant_rank_counts
    #         ),

    #     "applicant_rankings_max":
    #         max(
    #             applicant_rank_counts
    #         ),

    #     "application_counts":
    #         application_counts,

    #     "interview_counts":
    #         interview_counts,

    #     "ranked_program_counts":
    #         ranked_program_counts,

    #     "matched_flags":
    #         [
    #             1
    #             if applicant.matched_program
    #             is not None
    #             else 0
    #             for applicant
    #             in applicant_pool.values()
    #         ],

    #     "applications_per_program":
    #         applications_per_program,

    #     "applications_received_per_position":
    #         (
    #             sum(
    #                 len(program.applicants)
    #                 for program in programs.values()
    #             )
    #             /
    #             total_positions
    #             if total_positions > 0
    #             else None
    #         ),

    #     "program_applications":
    #         program_demand[
    #             "program_applications"
    #         ],

    #     "program_demand_df":
    #         demand_validation[
    #             "program_demand_df"
    #         ],

    #     "program_demand_2020_df":
    #         demand_validation[
    #             "program_demand_2020_df"
    #         ],

    #     "error_summary":
    #         demand_validation[
    #             "error_summary"
    #         ],

    #     "overall_error":
    #         demand_validation[
    #             "overall_error"
    #         ],

    #     "group_validation_df":
    #         demand_validation[
    #             "group_validation_df"
    #         ],

    #     "application_distribution_analysis":
    #         distribution_analysis,
            
    # }