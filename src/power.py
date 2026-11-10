# src/power.py

import ctypes


def prevent_sleep():

    ctypes.windll.kernel32.SetThreadExecutionState(
        0x80000000  # ES_CONTINUOUS
        | 0x00000001  # ES_SYSTEM_REQUIRED
        | 0x00000002  # ES_DISPLAY_REQUIRED
    )

def allow_sleep():

    ctypes.windll.kernel32.SetThreadExecutionState(
        0x80000000
    )