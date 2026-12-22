"""
sweep_controls.py

Persistent 1D/2D strength sweep grid builder (saves user bounds, step sizes,
and trial counts immediately via on_change callbacks into user_preferences.json).
"""

import numpy as np
import streamlit as st
from src.models.config import SimulationConfig
from src.ui.programs.preferences_editor import load_preferences, save_preferences


def _axis_range(min_val: float, max_val: float, step: float) -> list[float]:
    if np.isclose(min_val, max_val):
        return [round(float(min_val), 2)]
    vals = np.round(np.arange(min_val, max_val + 1e-6, step), 2)
    return [float(v) for v in vals if v <= round(max_val + 1e-6, 2)]


def _persist_sweep_settings() -> None:
    latest_prefs = load_preferences()
    app_cfg = dict(latest_prefs.get("app_settings", {}))
    sw = dict(app_cfg.get("sweep_settings", {}))
    key_map = {
        "sw_ov_min": "s_min",
        "sw_ov_max": "s_max",
        "sw_ov_step": "s_step",
        "sw_b_rmin": "r_min",
        "sw_b_rmax": "r_max",
        "sw_b_cmin": "c_min",
        "sw_b_cmax": "c_max",
        "sw_r_step": "r_step",
        "sw_c_step": "c_step",
        "sw_trials": "trials",
    }
    for widget_key, field_name in key_map.items():
        if widget_key in st.session_state:
            val = st.session_state[widget_key]
            sw[field_name] = int(val) if field_name == "trials" else float(val)
    app_cfg["sweep_settings"] = sw
    save_preferences({**latest_prefs, "app_settings": app_cfg})


def render_sweep_grid_controls(base_config: SimulationConfig) -> tuple[list[tuple[float, float]], int]:
    prefs = load_preferences()
    sw = dict(prefs.get("app_settings", {}).get("sweep_settings", {}))

    if not base_config.use_two_factor_strength:
        c1, c2, c3 = st.columns(3)
        s_min = float(c1.number_input("Min Strength", 0.10, 0.90, float(sw.get("s_min", 0.50)), 0.05, key="sw_ov_min", on_change=_persist_sweep_settings))
        s_max = float(c2.number_input("Max Strength", s_min, 0.95, max(s_min, float(sw.get("s_max", 0.90))), 0.05, key="sw_ov_max", on_change=_persist_sweep_settings))
        trials = int(c3.number_input("New Trials / Point", 50, 5000, int(sw.get("trials", 250)), 10, key="sw_trials", on_change=_persist_sweep_settings))
        with st.expander("Advanced Options"):
            step = float(st.number_input("Strength Step Size", 0.01, 0.25, float(sw.get("s_step", 0.05)), 0.01, key="sw_ov_step", on_change=_persist_sweep_settings))
        return [(v, v) for v in _axis_range(s_min, s_max, step)], trials

    c1, c2, c3, c4, c5 = st.columns(5)
    r_min = float(c1.number_input("Min Research", 0.10, 0.95, float(sw.get("r_min", 0.60)), 0.05, key="sw_b_rmin", on_change=_persist_sweep_settings))
    r_max = float(c2.number_input("Max Research", r_min, 0.99, max(r_min, float(sw.get("r_max", 0.85))), 0.05, key="sw_b_rmax", on_change=_persist_sweep_settings))
    c_min = float(c3.number_input("Min Clinical", 0.05, 0.90, float(sw.get("c_min", 0.15)), 0.05, key="sw_b_cmin", on_change=_persist_sweep_settings))
    c_max = float(c4.number_input("Max Clinical", c_min, 0.95, max(c_min, float(sw.get("c_max", 0.30))), 0.05, key="sw_b_cmax", on_change=_persist_sweep_settings))
    trials = int(c5.number_input("New Trials / Point", 50, 5000, int(sw.get("trials", 200)), 10, key="sw_trials", on_change=_persist_sweep_settings))

    with st.expander("Advanced Options"):
        a1, a2 = st.columns(2)
        r_step = float(a1.number_input("Research Step Size", 0.01, 0.25, float(sw.get("r_step", 0.05)), 0.01, key="sw_r_step", on_change=_persist_sweep_settings))
        c_step = float(a2.number_input("Clinical Step Size", 0.01, 0.25, float(sw.get("c_step", 0.05)), 0.01, key="sw_c_step", on_change=_persist_sweep_settings))

    r_vals = _axis_range(r_min, r_max, r_step)
    c_vals = _axis_range(c_min, c_max, c_step)
    return [(r, c) for r in r_vals for c in c_vals], trials