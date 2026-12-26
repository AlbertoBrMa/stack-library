import itertools
import math
import xml.etree.ElementTree as ET

import pytest
from figures.plot_axes import Plot
from figures.sig_laplace import (
    bode_points,
    draw_bode,
    draw_pz,
    nyquist_points,
    poly_eval,
    rational,
    s_axes,
    second_order_step,
    step_response,
    unwrapped_phases,
)
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def test_horner() -> None:
    assert poly_eval([1, 2, 3], 2) == 11
    h = rational([1], [1, 1])
    assert abs(h(1j)) == pytest.approx(1 / math.sqrt(2))


def test_unwrapped_phases_have_no_jumps() -> None:
    values = [complex(math.cos(a), math.sin(a)) for a in (-2.5, -3.0, 3.0, 2.5)]
    phases = unwrapped_phases(values)
    assert phases[2] == pytest.approx(math.degrees(3.0) - 360)
    assert all(abs(b - a) < 180 for a, b in itertools.pairwise(phases))


def test_third_order_phase_goes_past_minus_180() -> None:
    h = rational([1], [1, 3, 3, 1])
    _, phases = bode_points(h, [0.001, 0.1, 1, 10])
    assert phases[0][1] == pytest.approx(-1.08, abs=0.01)
    assert phases[-1][1] < -260


def test_nyquist_first_order_is_a_half_circle() -> None:
    pts = nyquist_points(rational([1], [1, 1]), [0, 1, 1e6])
    assert pts[0] == pytest.approx((1, 0))
    assert pts[1] == pytest.approx((0.5, -0.5))


def test_step_response_matches_second_order_formula() -> None:
    zeta, wn = 0.3, 2.0
    out = step_response([[0, 1], [-wn * wn, -2 * zeta * wn]], [0, wn * wn], 5, 2000)
    t, y = out[-1]
    assert y == pytest.approx(second_order_step(zeta, wn, t), abs=1e-6)
    assert second_order_step(1, wn, 1) == pytest.approx(1 - 3 * math.exp(-2))
    assert second_order_step(1 + 1e-12, wn, 1) == pytest.approx(1 - 3 * math.exp(-2))
    assert second_order_step(2, wn, 50) == pytest.approx(1)


def test_drawing_produces_marks() -> None:
    c = Canvas(300, 200)
    plot = Plot(40, 20, 240, 150, (-3, 1), (-2, 2))
    s_axes(c, plot)
    draw_pz(c, plot, [complex(-1, 1), complex(-1, -1)], [complex(-2, 0)])
    mag = Plot(40, 20, 240, 60, (1, 100), (-40, 0), x_log=True)
    ph = Plot(40, 100, 240, 60, (1, 100), (-90, 0), x_log=True)
    draw_bode(c, mag, ph, rational([1], [0.1, 1]), [1, 10, 100])
    root = parse(c.render())
    assert len(list(root.iter(f"{SVG}circle"))) == 1
    assert len(list(root.iter(f"{SVG}polyline"))) == 2 + 4 + 2
