import math

import pytest
from figures.em_electro import Seeds, Tracing, draw_seeded, either, near, outside, seeded_lines
from figures.em_model_constants import K_COULOMB
from figures.em_model_electro import (
    SHEET_ELECTRODE_R,
    SHEET_H,
    SHEET_SPACING,
    SHEET_V0,
    SHEET_W,
    Charge,
    on_electrode,
    point_field,
    point_potential,
    sheet_potential,
)
from figures.plot_axes import Plot
from figures.svg import Canvas
from grid_svg import elements, points

PLOT = Plot(0, 0, 200, 200, (-1.0, 1.0), (-1.0, 1.0))
DIPOLE = [Charge(1e-9, 0.5, 0.0), Charge(-1e-9, -0.5, 0.0)]


def test_point_field_is_coulomb_and_superposes() -> None:
    ex, ey = point_field([Charge(1e-9, 0.0, 0.0)])(0.0, 0.1)
    assert ex == pytest.approx(0) and ey == pytest.approx(K_COULOMB * 1e-9 / 0.01)
    ex, ey = point_field([Charge(1e-9, -0.1, 0), Charge(1e-9, 0.1, 0)])(0.0, 0.0)
    assert ex == pytest.approx(0) and ey == pytest.approx(0)


def test_field_is_minus_gradient_of_potential() -> None:
    v, h = point_potential(DIPOLE), 1e-7
    ex = -(v(0.3 + h, 0.4) - v(0.3 - h, 0.4)) / (2 * h)
    ey = -(v(0.3, 0.4 + h) - v(0.3, 0.4 - h)) / (2 * h)
    assert (ex, ey) == pytest.approx(point_field(DIPOLE)(0.3, 0.4), rel=1e-5)


def test_on_a_charge_the_models_are_infinite() -> None:
    assert point_potential(DIPOLE)(0.5, 0.0) == math.inf
    assert math.inf in point_field(DIPOLE)(0.5, 0.0)


def test_sheet_matches_the_table_of_chapter_7() -> None:
    table = [4.307, 3.531, 2.982, 2.5, 2.018, 1.469, 0.693, 0.881]
    xs = [-0.03, -0.02, -0.01, 0.0, 0.01, 0.02, 0.03, 0.06]
    assert [round(sheet_potential(x, 0.0), 3) for x in xs] == table
    edge = -SHEET_SPACING / 2 + SHEET_ELECTRODE_R
    assert sheet_potential(edge + 1e-9, 0.0) == pytest.approx(SHEET_V0, abs=1e-6)


def test_sheet_is_antisymmetric_and_undefined_on_the_electrodes() -> None:
    assert sheet_potential(0.02, 0.03) + sheet_potential(-0.02, 0.03) == pytest.approx(SHEET_V0)
    assert on_electrode(SHEET_SPACING / 2, 0.0)
    assert math.isnan(sheet_potential(-SHEET_SPACING / 2, 0.001))
    assert abs(sheet_potential(0.06, 0.0, 4) - sheet_potential(0.06, 0.0)) < 3e-3


def test_point_potential_superposes_and_falls_as_one_over_r() -> None:
    single = point_potential([Charge(1e-9, 0.0, 0.0)])
    assert single(0.1, 0.0) == pytest.approx(K_COULOMB * 1e-9 / 0.1)
    assert single(0.0, 0.2) == pytest.approx(single(0.1, 0.0) / 2)
    assert point_potential(DIPOLE)(0.0, 0.7) == pytest.approx(0.0, abs=1e-12)


def test_sheet_is_symmetric_across_the_axis_between_the_electrodes() -> None:
    for x, y in ((0.03, 0.02), (-0.1, 0.07), (0.12, -0.05)):
        assert sheet_potential(x, y) == pytest.approx(sheet_potential(x, -y), abs=1e-12)
        assert sheet_potential(x, y) + sheet_potential(-x, y) == pytest.approx(SHEET_V0)


def edge_slope(cells: int) -> float:
    h, x_edge = 1e-6, SHEET_W / 2
    return (sheet_potential(x_edge + h, 0.03, cells)
            - sheet_potential(x_edge - h, 0.03, cells)) / (2 * h)


def test_current_through_the_edges_vanishes_as_images_are_added() -> None:
    h, y_edge = 1e-6, SHEET_H / 2
    dy = (sheet_potential(0.05, y_edge + h) - sheet_potential(0.05, y_edge - h)) / (2 * h)
    assert dy == pytest.approx(0.0, abs=1e-4)
    assert abs(edge_slope(30)) < abs(edge_slope(10)) / 2 < abs(edge_slope(4)) / 4


def test_sheet_between_the_electrodes_is_stable_with_the_image_cells() -> None:
    for x in (-0.03, -0.01, 0.02, 0.03):
        assert sheet_potential(x, 0.0, 4) == pytest.approx(sheet_potential(x, 0.0), abs=1e-3)
        assert sheet_potential(x, 0.0, 30) == pytest.approx(sheet_potential(x, 0.0), abs=1e-3)


def test_seeds_are_spread_evenly_around_the_charge() -> None:
    starts = Seeds(1.0, 2.0, 0.5, 4).starts()
    assert starts[0] == pytest.approx((1.5, 2.0))
    assert starts[1] == pytest.approx((1.0, 2.5))
    assert all(math.dist(p, (1.0, 2.0)) == pytest.approx(0.5) for p in starts)


def test_stops() -> None:
    box = outside(PLOT)
    assert box(1.5, 0.0) and not box(0.0, 0.0)
    close = near([(0.5, 0.0)], 0.1)
    assert close(0.55, 0.0) and not close(0.0, 0.0)
    assert either(box, close)(0.55, 0.0) and not either(box, close)(0.0, 0.3)


def test_lines_from_the_positive_end_at_the_negative() -> None:
    field = point_field(DIPOLE)
    stop = either(outside(PLOT), near([(-0.5, 0.0)], 0.05))
    lines = seeded_lines(field, Seeds(0.5, 0.0, 0.05, 2), Tracing(0.01, 400), stop)
    inner = next(line for line in lines if line[-1][0] < 0)
    assert math.dist(inner[-1], (-0.5, 0.0)) < 0.05


def test_backward_lines_are_reversed_and_can_be_filtered() -> None:
    field = point_field([Charge(1e-9, 0.0, 0.0)])
    c = Canvas(200, 200)
    draw_seeded(c, PLOT, field, Seeds(0.0, 0.0, 0.5, 4), Tracing(-0.05, 5), outside(PLOT))
    first = points(elements(c, "polyline")[0])
    assert math.dist(first[0], PLOT.px(0, 0)) < math.dist(first[-1], PLOT.px(0, 0))
    filtered = Canvas(200, 200)
    draw_seeded(filtered, PLOT, field, Seeds(0.0, 0.0, 0.5, 4), Tracing(0.05, 5), outside(PLOT),
                keep=lambda line: line[0][0] > 0.1)
    assert len(elements(filtered, "polygon")) == 1       # una sola punta de flecha
