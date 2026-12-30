import math
from collections.abc import Callable

import pytest
from figures.ode_pde_bvp_model import (
    HBAR2_2M,
    WELL_DEPTH,
    WELL_HALF,
    robin_slope,
    shot_profile,
    well_levels,
    well_state,
)
from figures.ode_pde_model import FIN_M, H_AIR, K_AL, LENGTH, THETA_BASE

DERIVATIVE_STEP = 1e-7


def _derivative(f: Callable[[float], float], x: float) -> float:
    return (f(x + DERIVATIVE_STEP) - f(x - DERIVATIVE_STEP)) / (2 * DERIVATIVE_STEP)


def test_shot_profile_starts_at_the_base_with_the_given_slope() -> None:
    assert shot_profile(0.0, -50.0) == pytest.approx(THETA_BASE)
    assert _derivative(lambda x: shot_profile(x, -50.0), 0.0) == pytest.approx(-50.0, rel=1e-6)
    assert shot_profile(LENGTH, 0.0) == pytest.approx(THETA_BASE * math.cosh(FIN_M * LENGTH))


def test_robin_slope_meets_the_tip_condition() -> None:
    s = robin_slope()
    tip_slope = _derivative(lambda x: shot_profile(x, s), LENGTH)
    assert K_AL * tip_slope + H_AIR * shot_profile(LENGTH, s) == pytest.approx(0.0, abs=1e-4)
    assert s == pytest.approx(-271.7624, abs=1e-4)


def test_well_levels_match_the_chapter() -> None:
    assert pytest.approx(0.0381, abs=1e-4) == HBAR2_2M
    ground, excited = well_levels()
    assert (round(ground, 4), round(excited, 4)) == (0.1908, 0.7028)
    assert 0 < ground < excited < WELL_DEPTH


def test_well_states_are_continuous_and_have_the_right_parity() -> None:
    ground, excited = well_levels()
    for energy, even in ((ground, True), (excited, False)):
        inside = well_state(WELL_HALF, energy, even=even)
        outside = well_state(WELL_HALF + 1e-9, energy, even=even)
        assert outside == pytest.approx(inside, abs=1e-6)
        sign = 1 if even else -1
        assert well_state(-0.7, energy, even=even) == pytest.approx(sign * well_state(0.7, energy,
                                                                                     even=even))
    assert well_state(0.0, excited, even=False) == 0.0
