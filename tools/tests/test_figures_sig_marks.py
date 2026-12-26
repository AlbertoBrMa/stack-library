import xml.etree.ElementTree as ET

from figures.sig_marks import MARK_SIZE, axis_line, pole_mark, zero_mark
from figures.style import MUTE
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def test_pole_is_a_cross_centred_on_the_point() -> None:
    c = Canvas(100, 100)
    pole_mark(c, (50, 40), color="red")
    lines = list(parse(c.render()).iter(f"{SVG}polyline"))
    assert len(lines) == 2
    assert lines[0].get("points") == f"{50 - MARK_SIZE:g},{40 - MARK_SIZE:g} 56,46"
    assert all(line.get("stroke") == "red" for line in lines)


def test_zero_is_a_hollow_circle_and_axis_is_muted() -> None:
    c = Canvas(100, 100)
    zero_mark(c, (30, 20))
    axis_line(c, (0, 50), (100, 50))
    root = parse(c.render())
    circle = next(root.iter(f"{SVG}circle"))
    assert (circle.get("cx"), circle.get("cy"), circle.get("r")) == ("30", "20", f"{MARK_SIZE:g}")
    assert next(root.iter(f"{SVG}polyline")).get("stroke") == MUTE
