import xml.etree.ElementTree as ET

from figures.pcb_emc import board_outline, copper, part
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def texts(svg: str) -> list[str]:
    return [t.text or "" for t in parse(svg).iter(f"{SVG}text")]


def test_plan_view_pieces_render() -> None:
    c = Canvas(200, 100)
    board_outline(c, 10, 30, 180, 60, "placa")
    part(c, 20, 40, 40, 20, "U1")
    copper(c, [(60, 50), (120, 50)])
    svg = c.render()
    assert texts(svg) == ["placa", "U1"]
    assert 'stroke-width="5"' in svg
