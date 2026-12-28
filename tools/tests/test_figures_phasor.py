import math
import xml.etree.ElementTree as ET

import pytest
from figures.phasor import (
    ARC_LABEL_GAP,
    LABEL_GAP,
    Phasor,
    PhasorFrame,
    angle_arc,
    draw_phasors,
    reference_axis,
    to_px,
)
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def texts(c: Canvas) -> list[ET.Element]:
    root = ET.fromstring(c.render())  # noqa: S314 - SVG generado por nosotros
    return list(root.iter(f"{SVG}text"))


def test_frame_puts_the_imaginary_axis_upwards() -> None:
    assert to_px((100, 200), 10, 3 + 4j) == (130, 160)
    frame = PhasorFrame((100, 200), 50)
    assert frame.px(1 + 1j) == (150, 150)
    assert frame.px(-2j) == (100, 300)


def test_phasor_tip_adds_tail_and_value() -> None:
    assert Phasor(1 + 1j, "V", tail=2j).tip == 1 + 3j


def test_draw_phasors_labels_each_arrow_and_skips_null_ones() -> None:
    c = Canvas(300, 300)
    items = [Phasor(1, "V1"), Phasor(1j, "I", tail=1), Phasor(0j, "nada")]
    draw_phasors(c, PhasorFrame((150, 150), 50), items)
    assert [t.text for t in texts(c)] == ["V1", "I"]
    assert c.render().count("<polygon") == len(items) - 1


def test_label_beside_the_tip_follows_the_arrow_or_the_given_angle() -> None:
    c = Canvas(300, 300)
    items = [Phasor(-1, "izq"), Phasor(1, "arriba", label_angle=90)]
    draw_phasors(c, PhasorFrame((150, 150), 50), items)
    left, up = texts(c)
    assert left.get("text-anchor") == "end"
    assert float(left.get("x", "")) == 100 - LABEL_GAP
    assert up.get("text-anchor") == "middle"
    assert (float(up.get("x", "")), float(up.get("y", ""))) == (200, 150 - LABEL_GAP)


def test_label_at_offsets_the_label_from_the_midpoint() -> None:
    c = Canvas(300, 300)
    draw_phasors(c, PhasorFrame((50, 250), 100), [Phasor(1, "V", label_at=(5, -10))])
    (label,) = texts(c)
    assert (label.get("x"), label.get("y"), label.get("text-anchor")) == ("105", "240", "middle")


def test_angle_arc_draws_a_polyline_and_its_label() -> None:
    c = Canvas(300, 300)
    angle_arc(c, PhasorFrame((50, 250), 100), 40, 0, math.pi / 2, "δ")
    svg = c.render()
    assert "<polyline" in svg
    (label,) = texts(c)
    assert label.text == "δ"
    beyond = (40 + ARC_LABEL_GAP) * math.cos(math.pi / 4)
    assert float(label.get("x", "")) == pytest.approx(50 + beyond, abs=0.01)
    assert float(label.get("y", "")) == pytest.approx(250 - beyond, abs=0.01)


def test_reference_axis_is_dashed_and_labelled() -> None:
    c = Canvas(300, 100)
    reference_axis(c, (10, 50), 200, "ref")
    svg = c.render()
    assert "stroke-dasharray" in svg
    (label,) = texts(c)
    assert (label.text, label.get("x")) == ("ref", "216")
