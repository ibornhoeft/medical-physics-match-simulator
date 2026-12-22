"""
test_audit_regressions.py

Regression tests protecting all bug fixes from the v1.3.2 codebase audit:
1. Explorer <-> Estimator status normalization (outcome_sync.py)
2. Canonical ID count normalization (id_utils.py)
3. Applicant.program_affinity initialization & mutual-ranking matching guard
4. Empty-dataset resilience across analysis modules
"""

from pathlib import Path
import tomllib

from src.analysis.calibration_metrics import compute_calibration_metrics
import src.analysis.distribution_fit_analysis as dfa
import src.analysis.historical_distribution_analysis as hda
import src.analysis.program_demand_validation as pdv
from src.data.program_loader import load_programs
from src.models.applicant import Applicant
from src.models.program import Program
from src.simulation.matching import run_matching
from src.simulation.version import get_version
from src.ui.programs.outcome_sync import merge_estimator_outcome, to_estimator_outcome
from src.ui.simulation.id_utils import normalize_id_counts


def test_outcome_sync_preserves_detailed_explorer_statuses():
    assert to_estimator_outcome("Interviewed") == "Invited"
    assert to_estimator_outcome("Ranked") == "Invited"
    assert to_estimator_outcome("Rejected Outright") == "Rejected"
    assert to_estimator_outcome("Ghosted") == "Ghosted"
    assert to_estimator_outcome("Applied") == "Pending"

    assert merge_estimator_outcome("Ranked", "Invited") == "Ranked"
    assert merge_estimator_outcome("Rejected Outright", "Rejected") == "Rejected Outright"
    assert merge_estimator_outcome("Pending", "Rejected") == "Rejected Outright"
    assert merge_estimator_outcome("Applied", "Invited") == "Invited"


def test_normalize_id_counts_handles_ints_strings_and_names():
    progs = load_programs(year=2027, match_only=True)
    sample = next(iter(progs.values()))
    pid = sample.program_id
    out = normalize_id_counts({pid: 2, str(pid): 3, sample.name: 5})
    assert out[pid] == 10


def test_matching_skips_programs_that_did_not_rank_applicant():
    app0 = Applicant(id=0, strength=0.9)
    app1 = Applicant(id=1, strength=0.8)
    assert app0.program_affinity == {}

    prog = Program(id=0, desirability=0.5, positions=1)
    prog.ranked_applicants = [1]
    prog.build_rank_lookup()

    app0.ranked_programs = [0]
    app1.ranked_programs = [0]
    run_matching({0: app0, 1: app1}, {0: prog})

    assert app0.matched_program is None
    assert app1.matched_program == 0
    assert prog.matched_applicants == [1]


def test_analysis_modules_handle_empty_inputs_without_crashing(tmp_path, monkeypatch):
    empty_cal = compute_calibration_metrics({}, {}, year=2026, exclude_applicant_zero=True)
    assert empty_cal["num_applicants"] == 0
    assert empty_cal["overall_error"] == 0.0

    pdv_res = pdv.build_program_demand_validation({}, year=2026)
    assert pdv_res["program_demand_validation_df"].empty
    assert pdv_res["error_summary"] == {}
    assert pdv_res["overall_error"] == 0.0

    monkeypatch.chdir(tmp_path)
    (tmp_path / "data" / "outputs").mkdir(parents=True, exist_ok=True)
    hist_res = hda.build_historical_distribution_analysis({})
    assert not hist_res["summary_df"].empty

    monkeypatch.setattr(dfa, "OUTPUT_DIR", tmp_path / "data" / "outputs")
    fit_res = dfa.build_distribution_fit_analysis()
    assert fit_res["results_df"].empty


def test_version_lookup_works_from_any_working_directory(tmp_path, monkeypatch):
    expected = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    monkeypatch.chdir(tmp_path)
    get_version.cache_clear()
    assert get_version() == expected