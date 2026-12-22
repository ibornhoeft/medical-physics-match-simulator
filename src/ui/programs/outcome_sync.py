"""
outcome_sync.py

Shared outcome normalization between Program Explorer and Bayesian Strength Estimator.
"""

APPLIED_PLUS_STATUSES = {
    "Applied", "Invited", "Interviewed", "Ranked",
    "Interviewed and then Rejected", "Rejected Outright", "Ghosted",
}

INVITED_EQUIVALENT = {"Invited", "Interviewed", "Ranked", "Interviewed and then Rejected"}
REJECTED_EQUIVALENT = {"Rejected", "Rejected Outright"}
ESTIMATOR_OUTCOMES = ["Pending", "Invited", "Rejected", "Ghosted"]


def to_estimator_outcome(raw_status: str) -> str:
    if raw_status in INVITED_EQUIVALENT:
        return "Invited"
    if raw_status in REJECTED_EQUIVALENT:
        return "Rejected"
    if raw_status == "Ghosted":
        return "Ghosted"
    return "Pending"


def merge_estimator_outcome(existing_raw: str | None, new_est: str) -> str:
    if to_estimator_outcome(existing_raw or "Pending") == new_est:
        return existing_raw if existing_raw else new_est
    if new_est == "Rejected":
        return "Rejected Outright"
    return new_est