import math

import pytest
from figures.inst_model_electrodes import (
    current_shares,
    electrode_resistance,
    ring_segments,
    rod_segments,
    surface_fraction,
)


def test_single_rod_agrees_with_dwight() -> None:
    dwight = 200 / (2 * math.pi * 2) * (math.log(4 * 2 / 0.007) - 1)
    assert electrode_resistance(rod_segments(0, 0), 200) == pytest.approx(dwight, rel=0.01)


def test_two_rods_are_worse_than_the_ideal_parallel() -> None:
    one = electrode_resistance(rod_segments(0, 0), 200)
    near = electrode_resistance(rod_segments(0, 0) + rod_segments(2, 0), 200)
    far = electrode_resistance(rod_segments(0, 0) + rod_segments(8, 0), 200)
    assert one / 2 < far < near


def test_ring_is_close_to_the_itc_formula_and_shares_add_up() -> None:
    resistance, shares = current_shares(ring_segments(), 200)
    assert round(resistance, 2) == 10.86
    assert sum(shares) == pytest.approx(1)
    assert round(surface_fraction(ring_segments(), 200, 6, 4), 2) == 0.53
