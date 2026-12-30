import math

from figures.ode_num_plot import cross, log_steps
from figures.ode_num_rk import (
    DORMAND_PRINCE,
    FEHLBERG,
    KEPLER_PERIOD,
    KEPLER_START,
    adaptive,
    embedded_step,
    error_norm,
    kepler,
    orbit_error,
    step_factor,
)
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements

PLOT = Plot(0, 0, 100, 100, (0.0, 1.0), (0.0, 1.0))


def test_rows_sum_to_c_and_weights_to_one() -> None:
    for tab in (FEHLBERG, DORMAND_PRINCE):
        for row, c in zip(tab.a, tab.c, strict=True):
            assert math.isclose(sum(row), c, abs_tol=1e-14)
        assert math.isclose(sum(tab.b), 1.0)
        assert abs(sum(tab.d)) < 1e-15


def test_dormand_prince_is_first_same_as_last() -> None:
    assert DORMAND_PRINCE.fsal and DORMAND_PRINCE.a[-1] == DORMAND_PRINCE.b[:-1]


def test_embedded_step_is_exact_for_a_quartic() -> None:
    def f(t: float, _y: tuple[float, ...]) -> tuple[float, ...]:
        return (4 * t**3,)

    new, error, ks = embedded_step(f, 0.0, (0.0,), 1.0, DORMAND_PRINCE, f(0.0, (0.0,)))
    assert math.isclose(new[0], 1.0) and abs(error[0]) < 1e-14 and len(ks) == 7


def test_error_norm_scales_with_tolerance() -> None:
    assert math.isclose(error_norm((1e-6,), (0.0,), (0.0,), 1e-6), 1.0)
    assert math.isclose(error_norm((2e-6,), (1.0,), (1.0,), 1e-6), 1.0)


def test_step_factor_has_safety_and_handles_zero() -> None:
    assert step_factor(1.0, 4) == 0.9
    assert step_factor(0.0, 4) == 5.0


def test_adaptive_decay_matches_exponential_and_counts() -> None:
    run = adaptive(lambda _t, y: (-y[0],), 0.0, (1.0,), 2.0, DORMAND_PRINCE, 1e-8)
    assert abs(run.points[-1][1][0] - math.exp(-2.0)) < 1e-7
    accepted = len(run.points) - 1
    assert run.evaluations == 1 + 6 * (accepted + len(run.rejected))
    assert math.isclose(sum(h for _, h in run.steps()), 2.0)


def test_kepler_orbit_closes_and_fehlberg_counts_extra_evaluation() -> None:
    run = adaptive(kepler, 0.0, KEPLER_START, KEPLER_PERIOD, DORMAND_PRINCE, 1e-8)
    assert orbit_error(run.points[-1][1]) < 1e-4
    slow = adaptive(lambda _t, y: (-y[0],), 0.0, (1.0,), 1.0, FEHLBERG, 1e-6)
    assert slow.evaluations == 1 + 6 * (len(slow.points) - 1) + 5 * len(slow.rejected)


def test_cross_and_log_steps() -> None:
    c = Canvas(100, 100)
    cross(c, PLOT, 0.5, 0.5)
    assert len(elements(c, "polyline")) == 2
    assert log_steps([(0.0, 0.01), (1.0, 1.0)]) == [(0.0, -2.0), (1.0, 0.0)]
