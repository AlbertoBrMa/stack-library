import math

from figures.inst_model_substation import (
    JOIN_LIMIT,
    earth_fault_current,
    electrode_resistance,
    ground_potential,
    separation,
)


def test_reference_earth_fault_reproduces_chapter_24() -> None:
    r = electrode_resistance()
    assert math.isclose(r, 13.41)
    assert round(earth_fault_current(r)) == 363


def test_separation_is_where_the_hemisphere_potential_reaches_the_limit() -> None:
    current = earth_fault_current(electrode_resistance())
    d = separation(current, JOIN_LIMIT)
    assert math.isclose(ground_potential(current, d), JOIN_LIMIT)
    assert round(d, 1) == 11.5


def test_a_worse_earth_lowers_the_fault_current_but_raises_the_earth_potential() -> None:
    good, bad = electrode_resistance(100.0), electrode_resistance(400.0)
    assert earth_fault_current(bad) < earth_fault_current(good)
    assert earth_fault_current(bad) * bad > earth_fault_current(good) * good
