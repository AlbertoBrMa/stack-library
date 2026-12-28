import math
import xml.etree.ElementTree as ET

import pytest
from figures.mach_sync import FIRST_POLE_DEG, Section, salient_section
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"
CENTER = (180.0, 180.0)


def polygons(rotor_deg: float) -> list[list[tuple[float, float]]]:
    c = Canvas(360, 360)
    salient_section(c, CENTER, 150, Section(6, 4), rotor_deg, ["A", "B", "C"])
    root = ET.fromstring(c.render())  # noqa: S314 - SVG generado por nosotros
    return [
        [(float(x), float(y)) for x, y in (p.split(",") for p in poly.get("points", "").split())]
        for poly in root.iter(f"{SVG}polygon")
    ]


def angle_of(points: list[tuple[float, float]]) -> float:
    x = sum(p[0] for p in points) / len(points) - CENTER[0]
    y = CENTER[1] - sum(p[1] for p in points) / len(points)
    return math.degrees(math.atan2(y, x)) % 360


def test_salient_section_draws_every_pole_and_phase_name() -> None:
    c = Canvas(360, 360)
    salient_section(c, CENTER, 150, Section(6, 4), 0, ["A", "B", "C"])
    svg = c.render()
    assert svg.count("<polygon") == 6 + 4
    assert svg.count(">A<") == 2
    assert svg.count(">C<") == 2


def test_rotor_turns_and_stator_stays() -> None:
    still, turned = polygons(0), polygons(25)
    assert still[:6] == turned[:6]
    assert angle_of(still[6]) == pytest.approx(FIRST_POLE_DEG, abs=0.5)
    assert angle_of(turned[6]) == pytest.approx(FIRST_POLE_DEG + 25, abs=0.5)
    assert [angle_of(p) for p in turned[6:]] == pytest.approx([115, 205, 295, 25], abs=0.5)
