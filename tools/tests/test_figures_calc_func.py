from figures.calc_func import guides, origin_axes
from figures.plot_axes import Plot
from figures.style import MUTE
from figures.svg import Canvas
from grid_svg import elements, points, texts


def plot() -> Plot:
    return Plot(0, 0, 100, 100, (-1.0, 1.0), (-1.0, 1.0))


def test_origin_axes_cross_at_zero_and_label_ticks_and_names() -> None:
    c = Canvas(200, 200)
    origin_axes(plot(), c, [(0.5, "0,5")], [(0.5, "y0,5")])
    shafts = [points(e) for e in elements(c, "polyline")[:2]]
    assert shafts[0][0] == (0.0, 50.0)
    assert shafts[1][0] == (50.0, 100.0)
    assert {"0,5", "y0,5", "x", "y"} <= set(texts(c))


def test_origin_axes_move_to_the_edge_when_zero_is_outside() -> None:
    c = Canvas(200, 200)
    origin_axes(Plot(0, 0, 100, 100, (1.0, 2.0), (1.0, 2.0)), c, [], [])
    horizontal = points(elements(c, "polyline")[0])
    assert horizontal[0] == (0.0, 100.0)


def test_origin_axes_take_the_requested_colour() -> None:
    c = Canvas(200, 200)
    origin_axes(plot(), c, [], [], color=MUTE)
    assert elements(c, "polyline")[0].get("stroke") == MUTE


def test_guides_go_from_the_axis_through_the_point_to_the_other_axis() -> None:
    c = Canvas(200, 200)
    guides(plot(), c, 0.5, 0.5)
    assert points(elements(c, "polyline")[0]) == [(75.0, 50.0), (75.0, 25.0), (50.0, 25.0)]
