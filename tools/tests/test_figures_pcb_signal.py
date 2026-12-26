import math

import pytest
from figures.pcb_signal import Line, UnknownEndError, bounce, ramp, reflection


def test_reflection_of_open_short_and_matched_loads() -> None:
    assert reflection(math.inf, 50) == 1.0
    assert reflection(0, 50) == -1.0
    assert reflection(50, 50) == 0.0
    assert reflection(150, 50) == pytest.approx(0.5)


def test_ramp_rises_linearly_and_saturates() -> None:
    assert ramp(-1, 2) == 0.0
    assert ramp(1, 2) == 0.5
    assert ramp(3, 2) == 1.0
    assert ramp(1, 0) == 1.0


def test_matched_source_and_open_line_give_the_textbook_staircase() -> None:
    line = Line(vs=2.0, rs=50, z0=50, td=10, rl=math.inf, tr=0)
    assert bounce(line, 5, end="near") == pytest.approx(1.0)
    assert bounce(line, 25, end="near") == pytest.approx(2.0)
    assert bounce(line, 5, end="far") == 0.0
    assert bounce(line, 15, end="far") == pytest.approx(2.0)


def test_low_impedance_source_rings_and_settles_to_the_source_voltage() -> None:
    line = Line(vs=1.0, rs=10, z0=50, td=1, rl=math.inf, tr=0)
    first = bounce(line, 1.5, end="far")
    assert first == pytest.approx(2 * 50 / 60)
    assert bounce(line, 3.5, end="far") < 1.0
    assert bounce(line, 300.5, end="far") == pytest.approx(1.0, abs=1e-3)


def test_unknown_end_is_rejected() -> None:
    with pytest.raises(UnknownEndError):
        bounce(Line(1, 50, 50, 1, 50, 0), 1, end="middle")
