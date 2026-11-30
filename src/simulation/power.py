"""
power.py

Prevents OS idle sleep during long Monte Carlo simulations and sweeps.
"""

from contextlib import contextmanager
import ctypes
import sys

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002


def prevent_sleep(keep_display_on: bool = False) -> None:
    """Prevents Windows from entering idle sleep (and optionally keeps display awake)."""
    if not sys.platform.startswith("win"):
        return
    flags = ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    if keep_display_on:
        flags |= ES_DISPLAY_REQUIRED
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(flags)
    except Exception:
        pass


def allow_sleep() -> None:
    """Restores normal Windows idle sleep behavior."""
    if not sys.platform.startswith("win"):
        return
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)
    except Exception:
        pass


@contextmanager
def keep_awake(keep_display_on: bool = False):
    """Context manager guaranteeing sleep is re-enabled when a run finishes or errors."""
    prevent_sleep(keep_display_on=keep_display_on)
    try:
        yield
    finally:
        allow_sleep()