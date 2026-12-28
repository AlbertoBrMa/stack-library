import math
import xml.etree.ElementTree as ET

import pytest
from figures.mach_induction import (
    COIL_TURNS,
    Arrow,
    InductionMotor,
    SlipError,
    radial_coil,
    slip_ticks,
    tip,
    vector_diagram,
)
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def parse(c: Canvas) -> ET.Element:
    return ET.fromstring(c.render())  # noqa: S314 - SVG generado por nosotros


def test_reference_motor_matches_the_book_figures() -> None:
    m = InductionMotor()
    i1, _ = m.currents(0.035)
    assert m.torque(0.035) == pytest.approx(27.67, abs=0.01)
    assert m.torque(1.0) == pytest.approx(42.49, abs=0.01)
    assert abs(i1) == pytest.approx(7.55, abs=0.01)
    assert m.power_factor(0.035) == pytest.approx(0.877, abs=0.001)
    start, _ = m.currents(1.0)
    assert abs(start) == pytest.approx(46.3, abs=0.05)
    assert m.speed_rpm(0.035) == pytest.approx(1447.5)
    assert m.slip_at_rpm(1500) == 0


def test_negative_slip_gives_generator_torque() -> None:
    assert InductionMotor().torque(-0.035) < 0


def test_zero_slip_is_rejected() -> None:
    with pytest.raises(SlipError):
        InductionMotor().currents(0.0)


def test_at_frequency_scales_reactances_and_speed() -> None:
    m = InductionMotor().at_frequency(25, 100)
    assert (m.x1, m.x2, m.xm) == pytest.approx((1.1, 1.1, 37.5))
    assert (m.r1, m.r2, m.v_phase, m.n_sync) == (1.4, 1.1, 100, 750)
    assert math.isclose(InductionMotor().w_sync, 50 * math.pi)


def test_tip_uses_counterclockwise_angles_with_svg_y_down() -> None:
    x, y = tip((100, 100), 10, Arrow(2, 90))
    assert (round(x, 6), round(y, 6)) == (100, 80)


def test_vector_diagram_draws_axes_locus_and_arrows() -> None:
    c = Canvas(200, 200)
    vector_diagram(c, (100, 100), 40, [Arrow(1.5, 30, "F")], phase_axes=1.8, locus=1.5)
    root = parse(c)
    texts = [t.text for t in root.iter(f"{SVG}text")]
    assert texts == ["eje a", "eje b", "eje c", "F"]
    assert len(list(root.iter(f"{SVG}path"))) == 1
    assert len(list(root.iter(f"{SVG}polygon"))) == 1
    first_axis = next(root.iter(f"{SVG}polyline")).get("points")
    assert first_axis == "100,100 172,100"


def test_zero_length_and_unlabelled_arrows() -> None:
    c = Canvas(50, 50)
    vector_diagram(c, (25, 25), 10, [Arrow(0, 0, "nada"), Arrow(1, 0)])
    root = parse(c)
    assert list(root.iter(f"{SVG}text")) == []
    assert len(list(root.iter(f"{SVG}polygon"))) == 1


def test_slip_ticks_label_speed_and_slip() -> None:
    assert slip_ticks(1500, [1500, 750]) == [(1500, "1500 (s = 0)"), (750, "750 (s = 0,5)")]
    assert slip_ticks(1500, [1447.5]) == [(1447.5, "1448 (s = 0,04)")]


def test_radial_coil_returns_outer_end_along_its_axis() -> None:
    c = Canvas(300, 300)
    end = radial_coil(c, (150, 150), 90, 40, 60, 30, "a")
    assert (round(end[0], 6), round(end[1], 6)) == (150, 44)
    root = parse(c)
    assert len(list(root.iter(f"{SVG}polygon"))) == 2
    turns = [p.get("points") for p in root.iter(f"{SVG}polyline")]
    assert len(turns) == COIL_TURNS - 1
    assert turns[0] == "135,100 165,100"
    assert [t.text for t in root.iter(f"{SVG}text")] == ["a"]
