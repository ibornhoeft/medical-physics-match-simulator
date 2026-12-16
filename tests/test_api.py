from unittest.mock import patch
from fastapi.testclient import TestClient

from api.main import app
from src.models.program import Program

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/api/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["api_version"] == "2.0.0"


def test_get_program_years():
    res = client.get("/api/programs/years")
    assert res.status_code == 200
    body = res.json()
    assert body["default_year"] == 2027
    assert 2027 in body["years"]


@patch("api.routers.programs.load_programs")
def test_list_programs(mock_load):
    prog = Program(id=0, desirability=0.72, positions=2)
    prog.program_id = 101
    prog.name = "Example University Medical Center"
    prog.track = "Therapy"
    prog.match_program = True
    prog.match_code = "12345"
    prog.phd_required = False
    prog.historical_group = "Academic"
    prog.historical_desirability = 0.72
    prog.historical_sample_size = 5
    prog.historical_reliability = "High"
    prog.desirability_std = 0.08
    mock_load.return_value = {0: prog}

    res = client.get("/api/programs?year=2027&match_only=true")
    assert res.status_code == 200
    body = res.json()
    assert body["year"] == 2027
    assert body["count"] == 1
    assert body["programs"][0]["program_id"] == 101
    assert body["programs"][0]["name"] == "Example University Medical Center"


def test_preferences_roundtrip():
    ids = list((101, 102))
    sample = {
        "name": "Test Applicant",
        "ranking": ids,
        "tier1_cutoff": 1,
        "tier2_cutoff": 2,
        "interested_programs": ids,
        "applied_programs": ids,
        "program_statuses": {"101": "Ranked", "102": "Interviewed"},
        "interview_outcomes": {"101": "Invited"},
        "program_weight_overrides": {"101": 0.75},
        "whatif_ranking": ids,
        "whatif_t1": 1,
        "whatif_t2": 2,
        "app_settings": {"num_simulations": 2000},
    }

    put_res = client.put("/api/preferences", json=sample)
    assert put_res.status_code == 200
    assert put_res.json()["updated"] is True
    assert put_res.json()["ranking"] == ids

    get_res = client.get("/api/preferences")
    assert get_res.status_code == 200
    assert get_res.json()["name"] == "Test Applicant"
    assert get_res.json()["program_statuses"]["101"] == "Ranked"


def test_estimate_strength_integration():
    res = client.post(
        "/api/estimate-strength",
        json={
            "year": 2027,
            "use_flat_prior": False,
            "observations": list(
                (
                    {"program_id": 1, "outcome": "Invited", "interviews_per_slot": 8.0},
                    {"program_id": 2, "outcome": "Rejected", "interviews_per_slot": 8.0},
                )
            ),
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert 0.10 <= body["r_mean"] <= 0.99
    assert 0.05 <= body["c_mean"] <= 0.95
    assert len(body["r_vals"]) == 46
    assert len(body["c_vals"]) == 46