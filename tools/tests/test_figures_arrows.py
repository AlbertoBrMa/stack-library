import xml.etree.ElementTree as ET

import pytest
from figures.arrows import Look, axis_arrow, labelled_arrow
from figures.style import SMALL_SIZE
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def parse(c: Canvas) -> ET.Element:
    return ET.fromstring(c.render())  # noqa: S314 - SVG generado por nosotros


def first_point(polyline: ET.Element) -> tuple[float, float]:
    x, y = polyline.get("points", "").split()[0].split(",")
    return float(x), float(y)


def test_labelled_arrow_puts_the_label_where_asked_with_its_look() -> None:
    c = Canvas(200, 200)
    look = Look(color="red", size=SMALL_SIZE, anchor="end", italic=True)
    labelled_arrow(c, (10, 10), (100, 10), "v", (120, 30), look)
    text = next(parse(c).iter(f"{SVG}text"))
    assert (text.get("x"), text.get("y"), text.text) == ("120", "30", "v")
    assert text.get("text-anchor") == "end"
    assert text.get("fill") == "red"
    assert text.get("font-style") == "italic"


def test_labelled_arrow_without_label_or_too_short() -> None:
    c = Canvas(100, 100)
    labelled_arrow(c, (10, 10), (60, 10), None, (0, 0))
    labelled_arrow(c, (10, 10), (10.5, 10), "corta", (0, 0))
    root = parse(c)
    assert list(root.iter(f"{SVG}text")) == []
    assert len(list(root.iter(f"{SVG}polygon"))) == 1


def test_empty_label_still_writes_an_empty_text() -> None:
    c = Canvas(100, 100)
    labelled_arrow(c, (10, 10), (60, 10), "", (70, 10))
    assert [t.text for t in parse(c).iter(f"{SVG}text")] == [None]


def test_axis_arrow_returns_the_tip_and_labels_beyond_it() -> None:
    c = Canvas(300, 300)
    tip = axis_arrow(c, (100, 100), 50, 90, "q", gap=10)
    assert tip == pytest.approx((100, 50))
    text = next(parse(c).iter(f"{SVG}text"))
    assert (text.get("x"), text.get("y")) == ("100", "40")


def test_axis_arrow_back_and_without_head() -> None:
    c = Canvas(300, 300)
    axis_arrow(c, (100, 100), 50, 0, "x", back=20, head=False)
    root = parse(c)
    assert first_point(next(root.iter(f"{SVG}polyline"))) == (80, 100)
    assert list(root.iter(f"{SVG}polygon")) == []
