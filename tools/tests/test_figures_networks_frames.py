import xml.etree.ElementTree as ET

import pytest
from figures.networks_frames import Cell, Span, frame

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def texts(svg: str) -> list[str]:
    return [t.text or "" for t in parse(svg).iter(f"{SVG}text")]


def width(svg: str) -> float:
    return float(parse(svg).get("width", "0"))


def test_frame_draws_cells_in_order_with_their_spans() -> None:
    svg = frame(
        [Cell("cabecera", 100, "14 B", ["MAC"]), Cell("datos", 120, "46 a 1500 B")],
        [Span(0, 1, "trama")],
        title="trama Ethernet",
    )
    assert texts(svg) == ["trama Ethernet", "cabecera", "14 B", "MAC", "datos",
                          "46 a 1500 B", "trama"]
    assert width(svg) == 10 + 100 + 120 + 10


def test_frame_rejects_spans_outside_the_cells() -> None:
    with pytest.raises(ValueError, match="no hay esas casillas"):
        frame([Cell("a", 60)], [Span(0, 1, "x")])


def test_frame_rejects_text_that_does_not_fit() -> None:
    with pytest.raises(ValueError, match="no cabe"):
        frame([Cell("un nombre muy largo", 40)])


def test_frame_lower_levels_make_it_taller() -> None:
    cells = [Cell("a", 60), Cell("b", 60)]
    one = frame(cells, [Span(0, 1, "x")])
    two = frame(cells, [Span(0, 1, "x"), Span(0, 0, "y", level=1)])
    assert float(parse(two).get("height", "0")) > float(parse(one).get("height", "0"))
