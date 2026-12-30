import math

import pytest
from figures.calc_multi import (
    Face,
    Scene,
    Solid,
    Stroke,
    View,
    axis_names,
    axis_strokes,
    curve_on,
    draw_scene,
    prism,
    surface,
)
from figures.calc_multi_model import (
    BOWL_START,
    I_TOTAL,
    PLATE_POINT,
    R1,
    R2,
    Momentum,
    best_split,
    bowl,
    descent_path,
    isotherm_axes,
    losses,
    temperature,
    temperature_gradient,
    temperature_hessian,
)
from figures.style import BLUE, YEL
from figures.svg import Canvas
from grid_svg import elements, points, texts

TOP_VIEW = View((100.0, 100.0), 10.0, 5.0, 0.0, math.pi / 2)
SIDE_VIEW = View((100.0, 100.0), 10.0, 5.0, 0.0, 0.0)


def test_view_from_above_maps_x_right_and_y_up() -> None:
    assert TOP_VIEW.px((1.0, 0.0, 0.0)) == pytest.approx((110.0, 100.0))
    assert TOP_VIEW.px((0.0, 1.0, 0.0)) == pytest.approx((100.0, 90.0))
    assert TOP_VIEW.px((0.0, 0.0, 3.0)) == pytest.approx((100.0, 100.0))


def test_view_from_the_side_maps_z_up_and_y_into_the_page() -> None:
    assert SIDE_VIEW.px((0.0, 0.0, 2.0)) == pytest.approx((100.0, 90.0))
    assert SIDE_VIEW.depth((0.0, -1.0, 0.0)) > SIDE_VIEW.depth((0.0, 1.0, 0.0))


def test_higher_points_are_nearer_from_above() -> None:
    assert TOP_VIEW.depth((0.0, 0.0, 1.0)) > TOP_VIEW.depth((0.0, 0.0, 0.0))


def test_surface_has_one_cell_per_square_on_the_graph() -> None:
    cells = surface(lambda x, y: x + 2 * y, (0.0, 1.0), (0.0, 1.0), 3)
    assert len(cells) == 9
    for cell in cells:
        for x, y, z in cell.faces[0].points:
            assert z == pytest.approx(x + 2 * y)


def test_curve_on_lifts_points_to_the_surface() -> None:
    assert curve_on(lambda x, y: x * y, [(2.0, 3.0)]) == [(2.0, 3.0, 6.0)]


def test_prism_has_four_sides_and_a_lid_at_its_height() -> None:
    box = prism((0.0, 1.0), (0.0, 2.0), 3.0, top=BLUE)
    assert len(box.faces) == 5
    lid = box.faces[-1]
    assert lid.fill == BLUE
    assert all(z == 3.0 for _, _, z in lid.points)


def test_scene_paints_far_things_first() -> None:
    far = Solid([Face([(0.0, 5.0, 0.0), (1.0, 5.0, 0.0), (1.0, 6.0, 0.0)], fill=YEL)])
    near = Solid([Face([(0.0, -5.0, 0.0), (1.0, -5.0, 0.0), (1.0, -6.0, 0.0)], fill=BLUE)])
    c = Canvas(200, 200)
    draw_scene(c, SIDE_VIEW, Scene([near, far]))
    fills = [p.get("fill") for p in elements(c, "polygon")]
    assert fills == [YEL, BLUE]


def test_strokes_are_split_into_segments_and_arrows_get_a_head() -> None:
    c = Canvas(200, 200)
    line = Stroke([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (2.0, 0.0, 0.0)], arrow=True)
    draw_scene(c, TOP_VIEW, Scene(strokes=[line]))
    assert len(elements(c, "polyline")) == 2
    assert len(elements(c, "polygon")) == 1
    assert points(elements(c, "polyline")[0]) == [(100.0, 100.0), (110.0, 100.0)]


def test_axes_are_three_arrows_with_their_names() -> None:
    c = Canvas(200, 200)
    lengths = (2.0, 3.0, 4.0)
    draw_scene(c, SIDE_VIEW, Scene(strokes=axis_strokes(lengths)))
    axis_names(c, SIDE_VIEW, lengths, ("a", "b", "c"))
    assert len(elements(c, "polygon")) == 3
    assert texts(c) == ["a", "b", "c"]


def test_plate_matches_chapter_21() -> None:
    assert temperature(0.0, 0.0) == 65.0
    assert temperature(*PLATE_POINT) == pytest.approx(48.3099, abs=1e-4)
    gx, gy = temperature_gradient(*PLATE_POINT)
    assert (gx, gy) == pytest.approx((-13.986, 13.986), abs=1e-3)


def test_isotherm_axes_lie_on_the_isotherm() -> None:
    ax, ay = isotherm_axes(45.0)
    assert temperature(ax, 0.0) == pytest.approx(45.0)
    assert temperature(0.0, ay) == pytest.approx(45.0)
    assert ax == pytest.approx(1.665109, abs=1e-6)


def test_descent_shrinks_each_coordinate_by_its_factor() -> None:
    path = descent_path(Momentum(0.1), 1)
    assert path[0] == BOWL_START
    assert path[1] == pytest.approx((BOWL_START[0] * 0.9, BOWL_START[1] * 0.0))


def test_descent_diverges_past_the_step_limit() -> None:
    assert bowl(*descent_path(Momentum(0.21), 50)[-1]) > bowl(*BOWL_START)
    assert bowl(*descent_path(Momentum(0.19), 200)[-1]) < 1e-6


def test_momentum_reaches_the_minimum_sooner() -> None:
    plain = descent_path(Momentum(0.1), 30)[-1]
    heavy = descent_path(Momentum(0.1, 0.5), 30)[-1]
    assert bowl(*heavy) < bowl(*plain)


def test_best_split_is_the_current_divider_with_1_2_watts() -> None:
    i1, i2 = best_split()
    assert (i1, i2) == pytest.approx((0.6, 0.4))
    assert i1 + i2 == pytest.approx(I_TOTAL)
    assert losses(i1, i2) == pytest.approx(R1 * R2 / (R1 + R2) * I_TOTAL**2)
    assert losses(i1 + 0.01, i2 - 0.01) > losses(i1, i2)


def test_temperature_hessian_matches_finite_differences() -> None:
    x, y = PLATE_POINT
    h = 1e-4
    (fxx, fxy), (fyx, fyy) = temperature_hessian(x, y)
    assert fxy == fyx
    assert fxx == pytest.approx((temperature_gradient(x + h, y)[0]
                                 - temperature_gradient(x - h, y)[0]) / (2 * h), rel=1e-6)
    assert fyy == pytest.approx((temperature_gradient(x, y + h)[1]
                                 - temperature_gradient(x, y - h)[1]) / (2 * h), rel=1e-6)
    assert fxy == pytest.approx((temperature_gradient(x, y + h)[0]
                                 - temperature_gradient(x, y - h)[0]) / (2 * h), rel=1e-6)
