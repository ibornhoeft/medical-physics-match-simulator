import json
from unittest.mock import patch
from fastapi.testclient import TestClient

from api.main import app
from src.data import database

client = TestClient(app)


def _parse_sse_stream(raw_text: str) -> list[tuple[str, dict]]:
    events = []
    for block in raw_text.strip().split("\n\n"):
        if not block.strip():
            continue
        event_name = "message"
        data_obj = {}
        for line in block.splitlines():
            if line.startswith("event:"):
                event_name = line.split(":", 1)[1].strip()
            elif line.startswith("data:"):
                data_obj = json.loads(line.split(":", 1)[1].strip())
        events.append((event_name, data_obj))
    return events


def test_simulate_stream_and_sqlite_pooling(tmp_path):
    temp_db = tmp_path / "test_sim.db"
    prefs = {
        "name": "StreamTest",
        "ranking": list((1, 2, 3)),
        "tier1_cutoff": 2,
        "tier2_cutoff": 3,
        "interested_programs": list((1, 2, 3)),
        "applied_programs": list((1, 2, 3)),
        "program_statuses": {},
        "interview_outcomes": {},
        "program_weight_overrides": {},
        "whatif_ranking": list((1, 2, 3)),
        "whatif_t1": 2,
        "whatif_t2": 3,
        "app_settings": {},
    }

    with patch.object(database, "DATABASE_FILE", temp_db):
        payload = {
            "year": 2027,
            "trials": 20,
            "wave_size": 10,
            "num_applicants": 40,
            "pool_matching_runs": True,
            "preferences_override": prefs,
        }

        # Run 1: 20 trials in 2 waves -> persists to SQLite
        res1 = client.post("/api/simulate/stream", json=payload)
        assert res1.status_code == 200
        events1 = _parse_sse_stream(res1.text)
        names1 = list(e[0] for e in events1)
        assert names1 == list(("pool_init", "wave_progress", "wave_progress", "complete"))
        assert events1[0][1]["pooled"] is None
        assert events1[-1][1]["summary"]["trials"] == 20

        # Run 2: Another 20 trials -> pool_init sees 20 trials, complete pools to 40 trials
        res2 = client.post("/api/simulate/stream", json=payload)
        assert res2.status_code == 200
        events2 = _parse_sse_stream(res2.text)
        assert events2[0][1]["pooled"]["trials"] == 20
        assert events2[-1][1]["summary"]["trials"] == 40
        assert events2[-1][1]["summary"]["pooled_run_count"] == 2


def test_paired_simulation_stream():
    prefs = {
        "name": "PairedTest",
        "ranking": list((1, 2, 3)),
        "tier1_cutoff": 2,
        "tier2_cutoff": 3,
        "interested_programs": list((1, 2, 3)),
        "applied_programs": list((1, 2, 3)),
        "program_statuses": {},
        "interview_outcomes": {},
        "program_weight_overrides": {},
        "whatif_ranking": list((3, 2, 1)),
        "whatif_t1": 2,
        "whatif_t2": 3,
        "app_settings": {},
    }
    res = client.post(
        "/api/simulate/paired",
        json={
            "year": 2027,
            "trials": 20,
            "wave_size": 10,
            "num_applicants": 40,
            "preferences_override": prefs,
        },
    )
    assert res.status_code == 200
    events = _parse_sse_stream(res.text)
    assert events[-1][0] == "complete"
    assert events[-1][1]["baseline"]["trials"] == 20
    assert events[-1][1]["whatif"]["trials"] == 20
    assert "delta_match_probability" in events[-1][1]


def test_sweep_stream_and_cached(tmp_path):
    temp_db = tmp_path / "test_sweep.db"
    prefs = {
        "name": "SweepTest",
        "ranking": list((1, 2)),
        "tier1_cutoff": 1,
        "tier2_cutoff": 2,
        "interested_programs": list((1, 2)),
        "applied_programs": list((1, 2)),
        "program_statuses": {},
        "interview_outcomes": {},
        "program_weight_overrides": {},
        "whatif_ranking": list((1, 2)),
        "whatif_t1": 1,
        "whatif_t2": 2,
        "app_settings": {},
    }

    with patch.object(database, "DATABASE_FILE", temp_db):
        res = client.post(
            "/api/sweep/stream",
            json={
                "year": 2027,
                "r_values": list((0.50, 0.70)),
                "c_values": list((0.40, 0.60)),
                "trials_per_cell": 10,
                "wave_trials_per_cell": 10,
                "num_applicants": 40,
                "pool_matching_runs": True,
                "preferences_override": prefs,
            },
        )
        assert res.status_code == 200
        events = _parse_sse_stream(res.text)
        assert events[-1][0] == "complete"
        assert len(events[-1][1]["cells"]) == 4
        assert all(c["trials"] == 10 for c in events[-1][1]["cells"])