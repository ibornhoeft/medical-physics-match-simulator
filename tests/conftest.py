import logging
import pytest
from src.data import applicant_loader, database

_old_factory = logging.getLogRecordFactory()

def _record_factory(*args, **kwargs):
    record = _old_factory(*args, **kwargs)
    if "missing ScriptRunContext" in record.getMessage():
        record.levelno = logging.DEBUG
        record.levelname = "DEBUG"
    return record

logging.setLogRecordFactory(_record_factory)


class _SuppressScriptRunContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return "missing ScriptRunContext" not in record.getMessage()


def pytest_configure(config):
    filt = _SuppressScriptRunContextFilter()
    for name in (
        "streamlit",
        "streamlit.runtime.scriptrunner_utils.script_run_context",
        "streamlit.runtime.scriptrunner.script_run_context",
    ):
        logger = logging.getLogger(name)
        logger.setLevel(logging.ERROR)
        logger.addFilter(filt)
        for handler in logger.handlers:
            handler.addFilter(filt)


@pytest.fixture(autouse=True)
def isolate_user_data(tmp_path, monkeypatch):
    temp_prefs = tmp_path / "isolated_user_preferences.json"
    temp_db = tmp_path / "isolated_simulation_results.db"
    monkeypatch.setattr(applicant_loader, "DEFAULT_USER_PREFERENCES_PATH", temp_prefs)
    monkeypatch.setattr(applicant_loader, "LOCAL_PREFERENCE_CANDIDATES", [temp_prefs])
    monkeypatch.setattr(database, "DATABASE_FILE", temp_db)