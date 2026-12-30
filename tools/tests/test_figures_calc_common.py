import math

import pytest
from figures.calc_common import (
    DOT_RADIUS,
    EmptySegmentError,
    arc_points,
    clipped,
    decade_points,
    dot,
    dots,
    shade_under,
    straight,
    through,
    visible_runs,
)
from figures.plot_axes import Plot, SampleError, sample, spaced
from figures.style import BG
from figures.svg import Canvas
from grid_svg import elements, number, points

AX = Plot(0, 0, 100, 100, (0.0, 10.0), (0.0, 10.0))


def test_sample_includes_both_ends_in_equal_steps() -> None:
    assert spaced(0.0, 2.0, 4) == [0.0, 0.5, 1.0, 1.5, 2.0]
    assert sample(lambda x: x * x, 0.0, 2.0, 2) == [(0.0, 0.0), (1.0, 1.0), (2.0, 4.0)]


@pytest.mark.parametrize(("a", "b", "steps"), [(0.0, 1.0, 0), (0.0, 1.0, -3), (1.0, 1.0, 4),
                                                (2.0, 1.0, 4), (math.nan, 1.0, 4)])
def test_sample_needs_a_step_and_an_increasing_interval(a: float, b: float, steps: int) -> None:
    with pytest.raises(SampleError):
        spaced(a, b, steps)


def test_dot_is_filled_or_hollow() -> None:
    c = Canvas(100, 100)
    dot(AX, c, 2.0, 4.0, color="red")
    dots(AX, c, [(1.0, 1.0)], color="red")
    dot(AX, c, 6.0, 6.0, color="red", hollow=True)
    first, second, hollow = elements(c, "circle")
    assert (number(first, "cx"), number(first, "cy"), number(first, "r")) == (20, 60, DOT_RADIUS)
    assert first.get("fill") == "red" and second.get("fill") == "red"
    assert hollow.get("fill") == BG and hollow.get("stroke") == "red"


def test_joined_dots_add_one_line() -> None:
    c = Canvas(100, 100)
    dots(AX, c, [(0.0, 0.0), (1.0, 1.0), (2.0, 2.0)], joined=True)
    assert len(elements(c, "circle")) == 3 and len(elements(c, "polyline")) == 1


def test_straight_line_is_clipped_to_the_vertical_range() -> None:
    c = Canvas(100, 100)
    straight(AX, c, (5.0, 5.0), 2.0, (0.0, 10.0))
    (line,) = elements(c, "polyline")
    assert points(line) == [(25.0, 100.0), (75.0, 0.0)]


def test_horizontal_line_keeps_the_requested_span() -> None:
    c = Canvas(100, 100)
    straight(AX, c, (5.0, 3.0), 0.0, (2.0, 8.0))
    (line,) = elements(c, "polyline")
    assert points(line) == [(20.0, 70.0), (80.0, 70.0)]


@pytest.mark.parametrize(("point", "slope"), [((5.0, 20.0), 0.0), ((5.0, 30.0), 1.0)])
def test_line_outside_the_plot_raises(point: tuple[float, float], slope: float) -> None:
    with pytest.raises(EmptySegmentError):
        straight(AX, Canvas(100, 100), point, slope, (0.0, 10.0))


def test_through_draws_the_secant_of_two_points() -> None:
    c = Canvas(100, 100)
    through(AX, c, (1.0, 1.0), (3.0, 5.0), (0.0, 4.0))
    (line,) = elements(c, "polyline")
    assert points(line) == [(5.0, 100.0), (40.0, 30.0)]


def test_visible_runs_cut_at_the_crossed_edge() -> None:
    runs = visible_runs([(0.0, 0.0), (1.0, 1.0), (2.0, 3.0), (3.0, 1.0)], (-2.0, 2.0))
    assert runs == [[(0.0, 0.0), (1.0, 1.0), (1.5, 2.0)], [(2.5, 2.0), (3.0, 1.0)]]


def test_visible_runs_drop_curves_that_never_enter() -> None:
    assert visible_runs([(0.0, 5.0), (1.0, 6.0)], (-2.0, 2.0)) == []


def test_a_jump_across_the_whole_range_between_two_samples_is_drawn_between_both_edges() -> None:
    runs = visible_runs([(0.0, -4.0), (1.0, 4.0), (2.0, 5.0)], (-2.0, 2.0))
    assert runs == [[(0.25, -2.0), (0.75, 2.0)]]


def test_clipped_splits_a_curve_with_a_pole_sampled_branch_by_branch() -> None:
    c = Canvas(200, 200)
    ax = Plot(0, 0, 100, 100, (-1.0, 1.0), (-1.0, 1.0))
    for a, b in ((-1.0, -0.1), (0.1, 1.0)):
        clipped(ax, c, lambda x: 1 / x, a, b, steps=40)
    pieces = [points(e) for e in elements(c, "polyline")]
    assert len(pieces) == 2
    assert pieces[0][-1][1] == pytest.approx(100.0)
    assert pieces[1][0][1] == pytest.approx(0.0)


def test_clipped_stays_inside_the_plot() -> None:
    c = Canvas(300, 200)
    ax = Plot(20, 20, 260, 160, (-3.0, 3.0), (-1.0, 1.0))
    clipped(ax, c, lambda x: x * x * x, *ax.x_range, steps=60)
    ys = [y for line in elements(c, "polyline") for _, y in points(line)]
    assert min(ys) >= ax.top - 1e-6 and max(ys) <= ax.bottom + 1e-6


def test_shade_under_closes_the_curve_along_the_base_and_clips_to_the_axes() -> None:
    c = Canvas(300, 200)
    ax = Plot(0, 0, 100, 100, (0.0, 1.0), (0.0, 1.0))
    top = shade_under(ax, c, lambda x: 2 * x, (0.0, 1.0), fill="red", steps=10)
    assert len(top) == 11
    outline = points(elements(c, "polygon")[0])
    assert min(y for _, y in outline) == 0.0
    assert outline[-1] == (0.0, 100.0) and outline[11] == (100.0, 100.0)


def test_arc_points_turn_counterclockwise_in_either_direction() -> None:
    quarter = arc_points(2.0, 0.0, math.pi / 2, 4)
    assert quarter[0] == pytest.approx((2.0, 0.0))
    assert quarter[-1] == pytest.approx((0.0, 2.0), abs=1e-12)
    back = arc_points(2.0, math.pi / 2, 0.0, 4)
    for p, q in zip(back, reversed(quarter), strict=True):
        assert p == pytest.approx(q, abs=1e-12)


def test_decade_points_hit_the_powers_of_ten_exactly() -> None:
    xs = decade_points(-3, 1, 4)
    assert len(xs) == 17
    assert xs[0] == 1e-3 and xs[4] == 1e-2 and xs[12] == 1.0 and xs[-1] == 10.0
    assert xs[2] == pytest.approx(10 ** -2.5, rel=1e-15)
