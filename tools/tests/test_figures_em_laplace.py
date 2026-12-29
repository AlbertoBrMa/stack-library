from figures.em_fields import Grid
from figures.em_laplace import NODE_R, equipotentials, ground_plane, node
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements, number, points

PLOT = Plot(0, 0, 100, 100, (0.0, 1.0), (0.0, 1.0))


def test_one_contour_per_level() -> None:
    c = Canvas(100, 100)
    equipotentials(c, PLOT, lambda x, y: y, Grid(0, 1, 0, 1, 5, 5), (0.25, 0.75))
    lines = elements(c, "polyline")
    assert len(lines) == 2
    heights = sorted({round(y, 6) for line in lines for _, y in points(line)})
    assert heights == [25.0, 75.0]


def test_ground_plane_draws_the_plane_and_its_hatching() -> None:
    c = Canvas(100, 100)
    ground_plane(c, 0, 90, 50)
    lines = [points(p) for p in elements(c, "polyline")]
    assert lines[0] == [(0.0, 50.0), (90.0, 50.0)]
    hatch = lines[1:]
    assert len(hatch) == 10
    assert all(a[1] == 50.0 and b[1] > 50.0 and b[0] < a[0] for a, b in hatch)


def test_node_is_a_circle_of_the_default_radius() -> None:
    c = Canvas(20, 20)
    node(c, (10, 10), fill="white")
    (circle,) = elements(c, "circle")
    assert number(circle, "r") == NODE_R
