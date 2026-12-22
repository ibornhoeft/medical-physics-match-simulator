"""
test_program_loader.py

Verifies canonical 2027 program catalog loading, schema invariants, and desirability bounds.
"""

from src.data.program_loader import load_programs


def test_load_programs_returns_valid_2027_catalog():
    programs = load_programs(year=2027, match_only=True)
    assert len(programs) > 50

    for prog in list(programs.values())[:25]:
        assert isinstance(prog.program_id, int)
        assert isinstance(prog.name, str) and len(prog.name) > 0
        assert prog.positions >= 1
        assert 0.0 <= prog.desirability <= 1.0