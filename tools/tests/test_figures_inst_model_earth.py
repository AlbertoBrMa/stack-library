import math

import pytest
from figures.inst_model_earth import (
    RA_HOUSE,
    RA_HOUSE_DRY,
    RA_SHOP,
    fall_of_potential,
    feet_resistance,
    hemisphere_distance,
    hemisphere_potential,
    hemisphere_radius,
    rcd_max_edge,
    rcd_max_time,
    rcd_s_edges,
    ring_length,
    staircase,
    tt_fault,
    uca,
)


def test_house_earth_matches_the_shared_reference() -> None:
    assert ring_length() == 40
    assert RA_HOUSE == 10
    assert RA_HOUSE_DRY == 30
    current, touch = tt_fault()
    assert round(current, 2) == 7.67
    assert round(touch, 1) == 76.7


def test_rcd_times_and_threshold() -> None:
    assert rcd_max_time(0.020, 0.030) is None
    assert rcd_max_time(0.030, 0.030) == 0.3
    assert rcd_max_time(0.100, 0.030) == 0.15
    assert rcd_max_time(0.230, 0.030) == 0.04


def test_uca_follows_the_rat_table_and_interpolates_in_log_time() -> None:
    assert uca(0.2) == 528
    assert uca(20) == 50
    assert round(uca(0.08)) == 666
    assert feet_resistance(100) == 1150


def test_fall_of_potential_is_exact_near_62_percent() -> None:
    assert fall_of_potential(10, 200, 100, 62) == pytest.approx(10, rel=0.001)
    assert fall_of_potential(10, 200, 100, 30) < 10 < fall_of_potential(10, 200, 100, 90)
    assert hemisphere_potential(200, 1, 2) == pytest.approx(200 / (4 * math.pi))


def test_hemisphere_distance_and_radius_invert_the_potential() -> None:
    d = hemisphere_distance(200, 363, 1000)
    assert hemisphere_potential(200, 363, d) == pytest.approx(1000)
    r0 = hemisphere_radius(200, 13.41)
    assert hemisphere_potential(200, 1, r0) == pytest.approx(13.41)


def _flat(edge: list[tuple[float, float]]) -> list[float]:
    return [v for point in edge for v in point]


def test_rcd_edges_reproduce_the_steps_of_chapter_17() -> None:
    general = [(0.03, 0.3), (0.06, 0.3), (0.06, 0.15), (0.15, 0.15), (0.15, 0.04), (10, 0.04)]
    assert _flat(rcd_max_edge(0.03, 10)) == pytest.approx(_flat(general))
    low, high = rcd_s_edges(0.3, 10)
    assert low[0] == pytest.approx((0.15, 0.13)) and low[-1] == (10, 0.04)
    s_max = [(0.15, 0.5), (0.6, 0.5), (0.6, 0.2), (1.5, 0.2), (1.5, 0.15), (10, 0.15)]
    assert _flat(high) == pytest.approx(_flat(s_max))
    assert max(t for _, t in low) < min(t for _, t in high)


def test_staircase_without_steps_is_a_flat_line() -> None:
    assert staircase(1.0, (), (0.5,), 3.0) == [(1.0, 0.5), (3.0, 0.5)]


def test_shop_fault_of_chapter_17() -> None:
    current, _ = tt_fault(ra=RA_SHOP)
    assert round(current, 2) == 8.61
