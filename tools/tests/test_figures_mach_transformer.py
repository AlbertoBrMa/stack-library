import xml.etree.ElementTree as ET

import pytest
from figures.mach_transformer import TURN_PITCH, CoreLegsError, core, winding
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def parse(c: Canvas) -> ET.Element:
    return ET.fromstring(c.render())  # noqa: S314 - SVG generado por nosotros


def box(rect: ET.Element) -> tuple[float, ...]:
    return tuple(float(rect.get(k, "")) for k in ("x", "y", "width", "height"))


def test_core_returns_leg_centres_and_draws_one_window_between_each_pair() -> None:
    c = Canvas(400, 300)
    centres = core(c, 0, 0, 300, 200, 3, 40)
    assert centres == [(20, 100), (150, 100), (280, 100)]
    rects = [box(r) for r in parse(c).iter(f"{SVG}rect")]
    assert rects == [(0, 0, 300, 200), (40, 40, 90, 120), (170, 40, 90, 120)]


def test_two_leg_core_has_a_single_window() -> None:
    c = Canvas(200, 200)
    assert core(c, 10, 10, 100, 80, 2, 20) == [(20, 50), (100, 50)]
    rects = [box(r) for r in parse(c).iter(f"{SVG}rect")]
    assert rects[1:] == [(30, 30, 60, 40)]


def test_core_refuses_other_leg_counts() -> None:
    with pytest.raises(CoreLegsError):
        core(Canvas(10, 10), 0, 0, 10, 10, 4, 2)


def test_winding_draws_evenly_spaced_turns_inside_and_its_label() -> None:
    c = Canvas(200, 200)
    winding(c, (100, 100), 30, 70, "N1")
    root = parse(c)
    lines = [p.get("points") for p in root.iter(f"{SVG}polyline")]
    assert len(lines) == 70 // TURN_PITCH - 1
    assert lines[0] == "87,72 113,72"
    assert lines[-1] == "87,128 113,128"
    assert [t.text for t in root.iter(f"{SVG}text")] == ["N1"]
