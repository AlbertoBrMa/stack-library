import pytest
from figures.la_plane import VectorPlane
from figures.la_space import chain
from figures.svg import Canvas
from grid_svg import elements, points


def test_chain_returns_the_sum_of_the_steps() -> None:
    c = Canvas(200, 200)
    tip = chain(VectorPlane(100, 100, 10, 5), c, [(2.0, 1.0), (2.0, 1.0), (-1.0, 1.0)])
    assert tip == (3.0, 3.0)
    assert len(elements(c, "polygon")) == 3


def test_chain_arrows_are_dashed_and_start_where_the_previous_ends() -> None:
    c = Canvas(200, 200)
    chain(VectorPlane(100, 100, 10, 5), c, [(1.0, 0.0), (0.0, 1.0)], start=(1.0, 1.0))
    lines = elements(c, "polyline")
    assert all(line.get("stroke-dasharray") for line in lines)
    assert points(lines[0])[0] == pytest.approx((110, 90))
    assert points(lines[1])[0] == pytest.approx((120, 90))
