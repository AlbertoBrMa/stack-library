import math

import pytest
from figures.em_fields import Grid
from figures.ode_model_ref import (
    LV_A,
    LV_B,
    LV_C,
    LV_D,
    PENDULUM_DAMPING,
    RLC_R,
    damped_pendulum,
    lotka_volterra,
    pendulum,
    pendulum_acceleration,
    rlc_damping,
    rlc_step,
)
from figures.ode_plot import (
    StepCountError,
    axpy,
    bisect,
    combine,
    direction_field,
    equilibrium,
    rk4,
    rk4_step,
    slope_field,
    steady,
    trajectory,
    window_runs,
)
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements, points

PLOT = Plot(0, 0, 100, 100, (0.0, 1.0), (0.0, 1.0))


def test_steady_keeps_nine_significant_digits() -> None:
    assert steady(math.pi) == 3.14159265
    assert steady(1.0 / 3.0) == 0.333333333


def test_rk4_reaches_the_exponential_decay() -> None:
    path = rk4(lambda _t, y: (-y[0],), 0.0, (1.0,), 0.1, 10)
    assert len(path) == 11
    assert path[-1][0] == pytest.approx(1.0)
    assert path[-1][1][0] == pytest.approx(math.exp(-1.0), abs=1e-6)


def test_rk4_needs_one_step() -> None:
    with pytest.raises(StepCountError):
        rk4(lambda _t, y: y, 0.0, (1.0,), 0.1, 0)


def test_axpy_and_combine_add_scaled_states() -> None:
    assert axpy((1.0, 2.0), (3.0, 4.0), 0.5) == (2.5, 4.0)
    assert combine((1.0, 2.0), 0.5, (1.0, 2.0), ((1.0, 0.0), (0.0, 1.0))) == (1.5, 3.0)


def test_combine_ignores_missing_weights() -> None:
    assert combine((1.0,), 1.0, (), ()) == (1.0,)
    assert combine((1.0,), 1.0, (2.0,), ((3.0,), (5.0,))) == (7.0,)


def test_rk4_step_is_exact_for_a_cubic() -> None:
    y = rk4_step(lambda t, _y: (3 * t * t,), 0.0, (0.0,), 2.0)
    assert y[0] == pytest.approx(8.0)


def test_bisect_finds_the_root_from_either_side() -> None:
    assert bisect(lambda x: x * x - 2, 0.0, 2.0) == pytest.approx(math.sqrt(2), abs=1e-15)
    assert bisect(lambda x: 2 - x * x, 0.0, 2.0) == pytest.approx(math.sqrt(2), abs=1e-15)


def test_bisect_with_few_rounds_stops_early() -> None:
    assert bisect(lambda x: x - 0.3, 0.0, 1.0, rounds=1) == 0.25


def test_window_runs_cuts_where_the_path_leaves() -> None:
    runs = window_runs([(0.5, 0.5), (1.5, 0.5), (1.5, 0.6), (0.5, 0.6)], (0.0, 1.0), (0.0, 1.0))
    assert runs == [[(0.5, 0.5), (1.0, 0.5)], [(1.0, 0.6), (0.5, 0.6)]]


def test_window_runs_keeps_a_path_inside_whole() -> None:
    path = [(0.1, 0.1), (0.2, 0.3), (0.4, 0.2)]
    assert window_runs(path, (0.0, 1.0), (0.0, 1.0)) == [path]


def test_window_runs_drops_a_path_outside() -> None:
    assert window_runs([(2.0, 2.0), (3.0, 3.0)], (0.0, 1.0), (0.0, 1.0)) == []


def test_trajectory_draws_runs_and_an_arrow() -> None:
    c = Canvas(100, 100)
    trajectory(c, PLOT, [(0.1, 0.1), (0.5, 0.5), (0.9, 0.9)], arrow_at=0.5)
    assert points(elements(c, "polyline")[0]) == [(10.0, 90.0), (50.0, 50.0), (90.0, 10.0)]
    assert len(elements(c, "polygon")) == 1


def test_slope_field_draws_one_segment_per_point() -> None:
    c = Canvas(100, 100)
    slope_field(c, PLOT, lambda _t, _y: 0.0, Grid(0.25, 0.75, 0.25, 0.75, 2, 2), length=10)
    lines = elements(c, "polyline")
    assert len(lines) == 4
    first = points(lines[0])
    assert first[0][1] == first[1][1]
    assert first[1][0] - first[0][0] == pytest.approx(10.0)


def test_direction_field_skips_equilibria() -> None:
    c = Canvas(100, 100)
    direction_field(c, PLOT, lambda x, y: (x - 0.25, y - 0.25), Grid(0.25, 0.75, 0.25, 0.75, 2, 2))
    assert len(elements(c, "polygon")) == 3


def test_equilibrium_is_hollow_when_unstable() -> None:
    c = Canvas(100, 100)
    equilibrium(c, PLOT, (0.5, 0.5), stable=False)
    assert "bg" in (elements(c, "circle")[0].get("fill") or "")


def test_reference_rlc_damping_ratios() -> None:
    assert [rlc_damping(r) for r in RLC_R] == pytest.approx([0.1, 1.0, 5.0])


def test_reference_rlc_settles_on_the_step() -> None:
    f = rlc_step(RLC_R[1])
    assert f(0.0, (0.0, 1.0)) == (0.0, 0.0)


def test_reference_rlc_takes_any_input() -> None:
    assert rlc_step(RLC_R[0], -1.0)(0.0, (0.0, -1.0)) == (0.0, 0.0)


def test_pendulum_rests_at_the_bottom() -> None:
    assert pendulum(0.0, (0.0, 0.0)) == (0.0, 0.0)


def test_damped_pendulum_adds_the_friction() -> None:
    theta, omega = 0.3, 2.0
    assert damped_pendulum(0.0, (theta, omega)) == (
        omega, pendulum_acceleration(theta) - PENDULUM_DAMPING * omega)


def test_lotka_volterra_equilibrium() -> None:
    assert lotka_volterra(0.0, (LV_C / LV_D, LV_A / LV_B)) == pytest.approx((0.0, 0.0))
