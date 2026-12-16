import pytest
from src.data import applicant_loader, database


@pytest.fixture(autouse=True)
def isolate_user_data(tmp_path, monkeypatch):
    temp_prefs = tmp_path / "isolated_user_preferences.json"
    temp_db = tmp_path / "isolated_simulation_results.db"
    monkeypatch.setattr(applicant_loader, "DEFAULT_USER_PREFERENCES_PATH", temp_prefs)
    monkeypatch.setattr(applicant_loader, "LOCAL_PREFERENCE_CANDIDATES", list((temp_prefs,)))
    monkeypatch.setattr(database, "DATABASE_FILE", temp_db)