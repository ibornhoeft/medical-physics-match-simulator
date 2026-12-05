"""
dev_mode.py

Controls visibility of internal research weights, desirability scores, and calibration tools.
"""

import os
import streamlit as st


def is_dev_mode() -> bool:
    env_flag = os.getenv("MEDPHYS_DEV_MODE", "").strip().lower()
    if env_flag in ("1", "true", "yes", "on"):
        return True
    try:
        return bool(st.secrets.get("dev_mode", False))
    except Exception:
        return False