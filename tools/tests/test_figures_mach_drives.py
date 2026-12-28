import math
import xml.etree.ElementTree as ET

import pytest
from figures.mach_drives import (
    AXIS_BACK,
    AXIS_GAP,
    HEXAGON_GAP,
    REFERENCE,
    axes_pair,
    hexagon,
    svpwm_duties,
    torque,
    torque_curve,
    vector,
)
from figures.mach_induction import SlipError
from figures.svg import Canvas

V_RATED = 400 / math.sqrt(3)
SVG = "{http://www.w3.org/2000/svg}"


def parse(c: Canvas) -> ET.Element:
    return ET.fromstring(c.render())  # noqa: S314 - SVG generado por nosotros


def points(poly: ET.Element) -> list[tuple[float, float]]:
    return [(float(x), float(y)) for x, y in (p.split(",") for p in poly.get("points", "").split())]


def flat(pts: list[tuple[float, float]]) -> list[float]:
    return [v for p in pts for v in p]


def text_spots(root: ET.Element) -> list[tuple[str, float, float]]:
    return [(t.text or "", float(t.get("x", "")), float(t.get("y", "")))
            for t in root.iter(f"{SVG}text")]


def test_rated_and_starting_torque_match_the_book() -> None:
    assert torque(V_RATED, 50, 0.035) == pytest.approx(27.67, abs=0.01)
    assert torque(V_RATED, 50, 1.0) == pytest.approx(42.49, abs=0.01)


def test_torque_delegates_to_the_reference_motor() -> None:
    assert torque(V_RATED, 50, 0.05) == REFERENCE.torque(0.05)
    half = REFERENCE.at_frequency(25, V_RATED / 2)
    assert torque(V_RATED / 2, 25, 0.1) == half.torque(0.1)


def test_zero_slip_is_rejected() -> None:
    with pytest.raises(SlipError):
        torque(V_RATED, 50, 0.0)


def test_curve_ends_near_synchronous_speed() -> None:
    points_ = torque_curve(V_RATED, 25, steps=100)
    assert points_[0][0] == 0
    assert 742 < points_[-1][0] < 750


def test_svpwm_keeps_line_voltages_and_stays_inside() -> None:
    m = 2 / math.sqrt(3)
    for k in range(360):
        theta = math.radians(k)
        a, b, _ = svpwm_duties(m, theta)
        assert min(a, b) >= -1e-12 and max(a, b) <= 1 + 1e-12
        line = 0.5 * m * (math.cos(theta) - math.cos(theta - 2 * math.pi / 3))
        assert abs((a - b) - line) < 1e-9


def test_svpwm_clips_in_overmodulation() -> None:
    duties = svpwm_duties(1.5, 0.0)
    assert max(duties) == 1.0
    assert min(duties) == 0.0


def test_vector_returns_its_tip() -> None:
    c = Canvas(200, 200)
    tip = vector(c, (100, 100), 50, 0, label="v")
    assert tip == pytest.approx((150, 100))
    assert [t.text for t in parse(c).iter(f"{SVG}text")] == ["v"]


def test_hexagon_closes_through_the_six_tips_and_labels_them_outside() -> None:
    c = Canvas(200, 200)
    tips = hexagon(c, (100, 100), 40, ["1", "2", "3", "4", "5", "6"])
    expected = [(100 + 40 * math.cos(math.radians(60 * k)),
                 100 - 40 * math.sin(math.radians(60 * k))) for k in range(6)]
    assert flat(tips) == pytest.approx(flat(expected))
    root = parse(c)
    outline = points(next(root.iter(f"{SVG}polyline")))
    assert flat(outline) == pytest.approx(flat([*expected, expected[0]]), abs=0.01)
    spots = text_spots(root)
    assert [s[0] for s in spots] == ["1", "2", "3", "4", "5", "6"]
    assert spots[0][1:] == pytest.approx((100 + 40 + HEXAGON_GAP, 100))


def test_axes_pair_are_perpendicular_and_cross_behind_the_centre() -> None:
    c = Canvas(300, 300)
    axes_pair(c, (100, 100), 60, 30, ("d", "q"))
    root = parse(c)
    starts = [points(p)[0] for p in root.iter(f"{SVG}polyline")]
    back = 60 * AXIS_BACK
    for start, angle in zip(starts, (210, 300), strict=True):
        a = math.radians(angle)
        assert start == pytest.approx((100 + back * math.cos(a), 100 - back * math.sin(a)),
                                      abs=0.01)
    reach = 60 + AXIS_GAP
    (d, dx, dy), (q, qx, qy) = text_spots(root)
    assert (d, q) == ("d", "q")
    assert (dx - 100) * (qx - 100) + (dy - 100) * (qy - 100) == pytest.approx(0, abs=0.1)
    assert math.hypot(dx - 100, dy - 100) == pytest.approx(reach, abs=0.01)
