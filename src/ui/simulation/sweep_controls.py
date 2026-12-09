"""
sweep_controls.py

Simplified 1D/2D strength sweep grid builder (Min == Max locks an axis naturally).
"""

import numpy as np
import streamlit as st
from src.models.config import SimulationConfig


def _axis_range(min_val: float, max_val: float, step: float) -> list[float]:
    if np.isclose(min_val, max_val):
        return [round(float(min_val), 2)]
    vals = np.round(np.arange(min_val, max_val + 1e-6, step), 2)
    return [float(v) for v in vals if v <= round(max_val + 1e-6, 2)]


def render_sweep_grid_controls(base_config: SimulationConfig) -> tuple[list[tuple[float, float]], int]:
    if not base_config.use_two_factor_strength:
        c1, c2, c3 = st.columns(3)
        s_min = c1.number_input("Min Strength", 0.10, 0.90, 0.50, 0.05, key="sw_ov_min")
        s_max = c2.number_input("Max Strength", s_min, 0.95, 0.90, 0.05, key="sw_ov_max")
        trials = int(c3.number_input("New Trials / Point", 50, 2000, 250, 10, key="sw_trials"))
        with st.expander("Advanced Options"):
            step = st.number_input("Strength Step Size", 0.01, 0.25, 0.05, 0.01, key="sw_ov_step")
        return [(v, v) for v in _axis_range(s_min, s_max, step)], trials

    c1, c2, c3, c4, c5 = st.columns(5)
    r_min = c1.number_input("Min Research", 0.10, 0.95, 0.60, 0.05, key="sw_b_rmin")
    r_max = c2.number_input("Max Research", r_min, 0.99, 0.85, 0.05, key="sw_b_rmax")
    c_min = c3.number_input("Min Clinical", 0.05, 0.90, 0.15, 0.05, key="sw_b_cmin")
    c_max = c4.number_input("Max Clinical", c_min, 0.95, 0.30, 0.05, key="sw_b_cmax")
    trials = int(c5.number_input("New Trials / Point", 50, 2000, 200, 10, key="sw_trials"))

    with st.expander("Advanced Options"):
        a1, a2 = st.columns(2)
        r_step = a1.number_input("Research Step Size", 0.01, 0.25, 0.05, 0.01, key="sw_r_step")
        c_step = a2.number_input("Clinical Step Size", 0.01, 0.25, 0.05, 0.01, key="sw_c_step")

    r_vals = _axis_range(r_min, r_max, r_step)
    c_vals = _axis_range(c_min, c_max, c_step)
    return [(r, c) for r in r_vals for c in c_vals], trials