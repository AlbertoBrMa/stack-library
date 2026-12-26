import xml.etree.ElementTree as ET

import pytest
from figures.plot_axes import Plot
from figures.sig_discrete import freq_response, hold, polyval, signed_stems, zplane
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def test_polyval_evaluates_powers_of_z_inverse() -> None:
    assert polyval([1, 2, 3], 0.5) == pytest.approx(1 + 1 + 0.75)
    assert polyval([], 2) == 0


def test_moving_average_has_unit_gain_at_dc_and_a_zero_at_half_fs() -> None:
    b = [0.5, 0.5]
    assert abs(freq_response(b, [1], 0, 1000)) == pytest.approx(1)
    assert abs(freq_response(b, [1], 500, 1000)) == pytest.approx(0, abs=1e-12)


def test_first_order_iir_gain_at_dc() -> None:
    alpha = 0.25
    assert abs(freq_response([alpha], [1, alpha - 1], 0, 1000)) == pytest.approx(1)


def test_stems_and_hold_draw_one_line_per_sample_and_one_staircase() -> None:
    c = Canvas(200, 100)
    ax = Plot(10, 10, 180, 80, (0, 4), (-1, 1))
    signed_stems(ax, c, [(0, 1), (1, -1)])
    hold(ax, c, [(0, 0.5), (1, -0.5)], 1)
    root = parse(c.render())
    lines = list(root.iter(f"{SVG}polyline"))
    assert len(lines) == 3
    assert len(list(root.iter(f"{SVG}circle"))) == 2
    assert len(lines[-1].get("points", "").split()) == 4


def test_zplane_draws_unit_circle_poles_and_zeros() -> None:
    c = Canvas(200, 200)
    zplane(c, (100, 100), 60, [0.5 + 0.5j, 0.5 - 0.5j], [-1])
    root = parse(c.render())
    circles = list(root.iter(f"{SVG}circle"))
    assert len(circles) == 2
    assert circles[0].get("r") == "60"
    # Dos ejes y dos trazos por polo.
    assert len(list(root.iter(f"{SVG}polyline"))) == 2 + 2 * 2
