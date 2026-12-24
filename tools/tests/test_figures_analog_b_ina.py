import xml.etree.ElementTree as ET

from figures import analog_b_ina, schem
from schemdraw.util import Point

SVG = "{http://www.w3.org/2000/svg}"


def texts(svg: str) -> list[str]:
    root = ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros
    assert root.get("viewBox")
    return [span.text or "" for span in root.iter(f"{SVG}tspan")]


def draw(*, filtered: bool, out_name: str) -> tuple[str, analog_b_ina.InaPoints]:
    with schem.drawing() as d:
        points = analog_b_ina.instrumentation_amp(Point((0, 0)), out_name, filtered=filtered)
        analog_b_ina.reference(Point((0, -9)), filtered=filtered)
    return schem.to_svg(d), points


def test_stage_has_every_part_with_its_value() -> None:
    svg, _ = draw(filtered=False, out_name="sal")
    labels = set(texts(svg))
    for name in ("A1", "A2", "A3", "A4", "f1", "f2", "o1", "o2", "nm", "np", "dr", "sal"):
        assert name in labels
    for value in ("R5  47 kΩ", "R6  47 kΩ", "R7  10 kΩ", "R8  10 kΩ", "R9  82 kΩ"):
        assert value in labels
    assert "C9  220 nF" not in labels
    assert not any(label.startswith("C11") for label in labels)


def test_filtered_stage_adds_the_capacitors() -> None:
    svg, _ = draw(filtered=True, out_name="")
    labels = set(texts(svg))
    assert "C9  220 nF" in labels
    assert {"C10", "C11", "220 nF"} <= labels
    assert "sal" not in labels


def test_inputs_are_left_of_the_output_and_ordered() -> None:
    _, points = draw(filtered=False, out_name="sal")
    assert points.outn.y > points.outp.y
    assert points.out.x > points.outn.x
    assert points.outn.y - points.outp.y > analog_b_ina.GAP
