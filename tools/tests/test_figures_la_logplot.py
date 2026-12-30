from fractions import Fraction

import pytest
from figures.la_logplot import (
    NonPositiveError,
    decade_ticks,
    exponent,
    log_points,
    log_series,
    rate_line,
    series_line,
)
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements, points

PLOT = Plot(40.0, 20.0, 200.0, 100.0, (0.0, 10.0), (-6.0, 0.0))


def test_exponent_rounds_and_rejects_non_positive_values() -> None:
    assert exponent(1000.0) == 3.0 and exponent(2.0) == 0.30103
    assert exponent(Fraction(1, 100)) == -2.0
    with pytest.raises(NonPositiveError):
        exponent(0.0)


def test_log_points_convert_only_the_y() -> None:
    assert log_points([(1.0, 10.0), (2.5, 0.1)]) == [(1.0, 1.0), (2.5, -1.0)]


def test_log_series_stop_at_the_floor_or_at_zero() -> None:
    assert log_series([1.0, 0.01, 1e-7, 1.0], -6) == [(0.0, 0.0), (1.0, -2.0)]
    assert log_series([0.1, 0.0, 0.1], -6) == [(0.0, -1.0)]
    assert log_series([2.0], -6) == [(0.0, 0.30103)]


def test_decade_ticks_label_powers_of_ten() -> None:
    assert decade_ticks([-2, 0, 2]) == [(-2.0, "10\N{SUPERSCRIPT MINUS}\N{SUPERSCRIPT TWO}"),
                                        (0.0, "1"), (2.0, "10²")]


def test_series_line_joins_the_points() -> None:
    c = Canvas(300.0, 150.0)
    series_line(PLOT, c, [1.0, 0.1, 0.01], -6, color="red")
    assert len(elements(c, "circle")) == 3


def test_rate_line_follows_the_ratio() -> None:
    c = Canvas(300.0, 150.0)
    rate_line(PLOT, c, 1.0, 0.1, (0.0, 6.0))
    (start, end), = (points(line) for line in elements(c, "polyline"))
    assert start == pytest.approx(PLOT.px(0.0, 0.0)) and end == pytest.approx(PLOT.px(6.0, -6.0))
