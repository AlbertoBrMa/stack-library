import itertools
import math

import pytest
from figures.inst_model_protection import (
    CHECK,
    CHECK_WINDOW_S,
    CONVENTIONAL_S,
    FLOOR_S,
    GG_GATES,
    NON_TRIP,
    TRIP,
    ArcBreaker,
    Fault,
    breaker_time,
    class3_limit,
    fault_current,
    gg_fuse,
    let_through,
    surge_8_20,
    surge_10_350,
    varistor_voltage,
)
from figures.inst_protection import (
    SymbolError,
    band,
    breaker_edges,
    chain,
    chain_height,
    fuse_points,
)
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements


@pytest.mark.parametrize("curve", ["B", "C", "D"])
def test_breaker_bands_meet_en_60898_points(curve: str) -> None:
    assert breaker_time(NON_TRIP, curve, "fast") > CONVENTIONAL_S
    assert breaker_time(TRIP, curve, "slow") < CONVENTIONAL_S
    for edge in ("fast", "slow"):
        assert CHECK_WINDOW_S[0] <= breaker_time(CHECK, curve, edge) <= CHECK_WINDOW_S[1]


def test_unknown_curve_is_rejected() -> None:
    with pytest.raises(ValueError, match="curva"):
        breaker_time(2.0, "K")


def test_class3_limits_of_the_chapter_15_table() -> None:
    assert class3_limit("C", 16, 6000) == 40000
    assert class3_limit("C", 63, 6000) == 75000
    assert class3_limit("B", 32, 4500) == 32000


@pytest.mark.parametrize("rating", sorted(GG_GATES))
def test_gg_model_passes_through_the_gates(rating: int) -> None:
    model = gg_fuse(rating)
    i10, i5, i01_min, i01_max = GG_GATES[rating]
    assert model.time(i10) >= 10
    assert model.time(i5) <= 5
    assert model.time(i01_min) >= 0.1 >= model.time(i01_max)


def test_toy_limiter_reproduces_chapter_15() -> None:
    limited = fault_current(Fault(), ArcBreaker())
    prospective = fault_current(Fault(), None)
    assert max(i for _, i in limited) == pytest.approx(3673, rel=0.01)
    assert let_through(limited) == pytest.approx(16813, rel=0.01)
    assert let_through(prospective) == pytest.approx(178135, rel=0.01)


def test_extinguished_arc_leaves_a_quiet_current_with_a_coarse_step() -> None:
    for step in (1e-6, 5e-6):
        tail = [abs(i) for t, i in fault_current(Fault(), ArcBreaker(), step=step) if t > 0.006]
        assert max(tail) < 1.0


def test_surges_and_varistor_of_chapter_18() -> None:
    assert surge_8_20(3 * 3.9e-6, 5000) == pytest.approx(5000)
    assert surge_8_20(0, 5000) == 0.0
    assert max(surge_10_350(k * 1e-6, 1.0) for k in range(1, 60)) == pytest.approx(1, rel=1e-3)
    assert varistor_voltage(5000) == pytest.approx(1297, abs=1)


def test_breaker_edges_fall_to_the_floor_at_their_thresholds() -> None:
    fast, slow = breaker_edges("C", 16, 1000)
    assert (80, FLOOR_S) in fast and (160, FLOOR_S) in slow
    assert all(t < math.inf for _, t in fast + slow)


def test_fuse_points_start_above_the_asymptote() -> None:
    model = gg_fuse(100)
    pts = fuse_points(model, 3000)
    assert pts[0][0] > model.asymptote
    assert all(t >= FLOOR_S for _, t in pts)
    assert all(a[1] > b[1] for a, b in itertools.pairwise(pts))


def test_band_draws_a_translucent_polygon_and_two_edges() -> None:
    c = Canvas(200, 200)
    ax = Plot(10, 10, 180, 180, (10, 1000), (0.005, 10000), x_log=True, y_log=True)
    fast, slow = breaker_edges("B", 10, 1000)
    band(c, ax, fast, slow, fill="red")
    assert len(elements(c, "polygon")) == 1 and 'fill-opacity="0.35"' in c.render()
    assert len(elements(c, "polyline")) == 2


def test_chain_stacks_symbols_and_reports_its_height() -> None:
    items = [("fuse", "F"), ("meter", ""), ("breaker", "IGA"), ("rcd", "S")]
    c = Canvas(100, 400)
    end = chain(c, 50, 0, items)
    assert end[0] == 50 and end[1] == pytest.approx(chain_height(items))
    with pytest.raises(SymbolError):
        chain(c, 50, 0, [("lamp", "")])
