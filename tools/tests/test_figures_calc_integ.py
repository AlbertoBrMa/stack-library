import math

import pytest
from figures.calc_integ import (
    OddPiecesError,
    Rule,
    UnknownRuleError,
    extreme,
    height,
    pieces,
)
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements, points


def test_extreme_finds_the_crest_inside_a_piece() -> None:
    assert extreme(math.sin, 0.0, math.pi, upper=True) == pytest.approx(1.0)
    assert extreme(math.sin, 0.0, math.pi, upper=False) == pytest.approx(0.0, abs=1e-12)


@pytest.mark.parametrize(
    ("rule", "expected"), [("left", 0.0), ("right", 4.0), ("mid", 1.0), ("upper", 4.0)],
)
def test_height_follows_the_rule(rule: Rule, expected: float) -> None:
    assert height(lambda x: x * x, 0.0, 2.0, rule) == pytest.approx(expected)


def test_height_rejects_rules_without_a_single_height() -> None:
    with pytest.raises(UnknownRuleError):
        height(math.sin, 0.0, 1.0, "trap")


def test_pieces_draws_one_polygon_per_piece_and_returns_the_edges() -> None:
    c = Canvas(200, 100)
    ax = Plot(0, 0, 200, 100, (0.0, 2.0), (0.0, 4.0))
    edges = pieces(c, ax, lambda x: x * x, 0.0, 2.0, 4, "left")
    assert edges == pytest.approx([0.0, 0.5, 1.0, 1.5, 2.0])
    polygons = elements(c, "polygon")
    assert len(polygons) == 4
    assert points(polygons[1])[1] == pytest.approx(ax.px(0.5, 0.25))


def test_simpson_pieces_follow_the_parabola_through_three_points() -> None:
    c = Canvas(200, 100)
    ax = Plot(0, 0, 200, 100, (0.0, 2.0), (0.0, 4.0))
    pieces(c, ax, lambda x: x * x, 0.0, 2.0, 2, "simpson")
    outline = points(elements(c, "polygon")[0])
    assert ax.px(1.0, 1.0) in [pytest.approx(p) for p in outline]


def test_simpson_rejects_an_odd_number_of_pieces() -> None:
    with pytest.raises(OddPiecesError):
        pieces(Canvas(10, 10), Plot(0, 0, 10, 10, (0, 1), (0, 1)), math.sin, 0.0, 1.0, 3, "simpson")
