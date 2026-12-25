import xml.etree.ElementTree as ET

import pytest
from figures.networks_ladder import Actor, Arrow, Note, Step, ladder, layout

SVG = "{http://www.w3.org/2000/svg}"


def parse(svg: str) -> ET.Element:
    return ET.fromstring(svg)  # noqa: S314 - SVG generado por nosotros


def texts(svg: str) -> list[str]:
    return [t.text or "" for t in parse(svg).iter(f"{SVG}text")]


def width(svg: str) -> float:
    return float(parse(svg).get("width", "0"))


def test_ladder_draws_heads_messages_notes_and_dividers() -> None:
    svg = ladder(
        ["cliente", "servidor"],
        [
            Step(notes={"servidor": "LISTEN"}),
            Step(Arrow("cliente", "servidor", "SYN", "con opciones"), {"cliente": "SYN_SENT"}),
            Step(divider="datos"),
        ],
    )
    assert texts(svg) == ["cliente", "servidor", "LISTEN", "SYN", "con opciones",
                          "SYN_SENT", "datos"]


def test_ladder_notes_go_outside_the_outer_lifelines() -> None:
    svg = ladder(["a", "b"], [Step(notes={"a": "IZQ", "b": "DER"})], spacing=200)
    found = {t.text: t for t in parse(svg).iter(f"{SVG}text")}
    assert found["IZQ"].get("text-anchor") == "end"
    assert found["DER"].get("text-anchor") == "start"
    assert float(found["IZQ"].get("x", "0")) < float(found["DER"].get("x", "0"))


def test_ladder_widens_the_margins_for_long_notes() -> None:
    short = ladder(["a", "b"], [Step(notes={"a": "x"})])
    long = ladder(["a", "b"], [Step(notes={"a": "connect()  SYN_SENT y algo más largo"})])
    assert width(long) > width(short)


def test_ladder_layout_places_actors_at_even_spacing() -> None:
    actors = [Actor("a"), Actor("b", "detalle"), Actor("c")]
    plan = layout(actors, [], 100, 80)
    assert plan.xs["b"] - plan.xs["a"] == 100
    assert plan.xs["c"] - plan.xs["b"] == 100
    assert plan.head_height > 36


def test_ladder_rejects_unknown_actors() -> None:
    with pytest.raises(ValueError, match="no es ningún participante"):
        ladder(["a", "b"], [Step(Arrow("a", "z", "x"))])


def test_ladder_arrow_both_ways_has_two_heads() -> None:
    one = ladder(["a", "b"], [Step(Arrow("a", "b", "x"))])
    both = ladder(["a", "b"], [Step(Arrow("a", "b", "x", both=True))])
    heads = len(list(parse(both).iter(f"{SVG}polygon")))
    assert heads == len(list(parse(one).iter(f"{SVG}polygon"))) + 1


def test_ladder_multiline_detail_makes_the_row_taller() -> None:
    one = ladder(["a", "b"], [Step(Arrow("a", "b", "x", "una"))])
    two = ladder(["a", "b"], [Step(Arrow("a", "b", "x", "una\ndos"))])
    assert "dos" in texts(two)
    assert float(parse(two).get("height", "0")) > float(parse(one).get("height", "0"))


def test_ladder_sans_notes_are_muted() -> None:
    svg = ladder(["a", "b"], [Step(notes={"b": Note("(espera)", mono=False)})])
    found = next(t for t in parse(svg).iter(f"{SVG}text") if t.text == "(espera)")
    assert "mute" in (found.get("fill") or "")
    assert found.get("font-family") is None


def test_ladder_without_actors_says_so() -> None:
    with pytest.raises(ValueError, match="al menos un participante"):
        ladder([], [])
