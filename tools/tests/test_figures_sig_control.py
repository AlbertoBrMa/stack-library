import xml.etree.ElementTree as ET

from figures.blocks import BlockDiagram
from figures.sig_control import (
    LoopLabels,
    Stage,
    feedback_loop,
    summer,
    summer_body,
    summer_point,
)
from figures.svg import Canvas

SVG = "{http://www.w3.org/2000/svg}"


def texts(svg: str) -> list[str]:
    root = ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros
    return [t.text or "" for t in root.iter(f"{SVG}text")]


def test_summer_draws_sigma_and_signs() -> None:
    d = BlockDiagram(100, 100)
    summer(d, 50, 50, {"left": "+", "bottom": "-"})
    found = texts(d.svg())
    assert "\N{GREEK CAPITAL LETTER SIGMA}" in found
    assert "+" in found
    assert "\N{MINUS SIGN}" in found


def test_summer_body_draws_the_circle_and_the_given_symbol_only() -> None:
    c = Canvas(100, 100)
    summer_body(c, (50, 50), "+")
    assert texts(c.render()) == ["+"]
    assert c.render().count("<circle") == 1


def test_summer_point_is_on_the_circle_edge() -> None:
    assert summer_point(50, 50, "left") == (36, 50)
    assert summer_point(50, 50, "bottom") == (50, 64)


def test_feedback_loop_has_all_stages_and_labels() -> None:
    svg = feedback_loop(
        Stage("PID", ["Kp, Ti, Td"]), Stage("Planta"), Stage("Sensor", ["NTC"]),
        labels=LoopLabels(ref="consigna"),
    )
    found = texts(svg)
    for text in ("PID", "Planta", "Sensor", "NTC", "consigna", "d", "y"):
        assert text in found


def test_feedback_loop_without_disturbance_has_one_summer() -> None:
    svg = feedback_loop(Stage("C"), Stage("G"), Stage("H"), disturbance=False)
    sigmas = [t for t in texts(svg) if t == "\N{GREEK CAPITAL LETTER SIGMA}"]
    assert len(sigmas) == 1
