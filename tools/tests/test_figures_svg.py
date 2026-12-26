import xml.etree.ElementTree as ET

import pytest
from figures.style import BLUE, INK, text_width
from figures.svg import Canvas, TextStyle, arrow_head, num, shorten

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def test_num_is_short_and_never_negative_zero() -> None:
    assert num(3.0) == "3"
    assert num(2.456) == "2.46"
    assert num(-0.001) == "0"


def test_arrow_head_points_at_the_tip() -> None:
    tip, left, right = arrow_head((100, 0), (0, 0))
    assert tip == (100, 0)
    assert left[0] == right[0] < 100
    assert left[1] == -right[1]


def test_shorten_stops_before_the_tip() -> None:
    assert shorten((10, 0), (0, 0), 4) == (6, 0)


def test_canvas_renders_valid_svg_with_page_colours() -> None:
    canvas = Canvas(200, 100)
    canvas.rect(10, 10, 50, 30)
    canvas.arrow([(0, 50), (100, 50)], color=BLUE)
    canvas.text(20, 20, "a < b & c", TextStyle(mono=True))
    root = parse(canvas.render())
    assert root.get("viewBox") == "0 0 200 100"
    texts = [t.text for t in root.iter(f"{SVG}text")]
    assert texts == ["a < b & c"]
    assert INK in canvas.render()
    assert "#000" not in canvas.render()


@pytest.mark.parametrize(("text", "mono"), [("abc", False), ("abc", True)])
def test_text_width_grows_with_length(text: str, mono: bool) -> None:
    assert text_width(text * 2, mono=mono) == 2 * text_width(text, mono=mono)


def test_text_without_rotation_is_a_bare_text_element() -> None:
    c = Canvas(100, 100)
    c.text(10, 20, "a")
    assert len(c.parts) == 1
    assert c.parts[0].startswith("<text ")


def test_rotated_text_is_wrapped_in_a_group_turning_around_its_anchor() -> None:
    c = Canvas(100, 100)
    c.text(10.5, 20, "a", rotate=-90)
    groups = list(parse(c.render()).iter(f"{SVG}g"))
    assert len(groups) == 1
    assert groups[0].get("transform") == "rotate(-90 10.5 20)"
    assert [t.text for t in groups[0].iter(f"{SVG}text")] == ["a"]
