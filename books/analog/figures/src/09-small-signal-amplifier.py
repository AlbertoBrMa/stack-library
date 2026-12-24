"""Capítulo 9: el amplificador de referencia en pequeña señal."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

STEP = 1.8
HEIGHT = 3.0
GAP = 2.2


def drop(x: float, part: elm.Element, label: str) -> None:
    """Un elemento vertical desde la línea de arriba (y = 0) hasta la masa, con sus nudos."""
    part.down().at((x, 0)).length(HEIGHT).label(label, loc="bottom")
    elm.Dot().at((x, 0))
    elm.Dot().at((x, -HEIGHT))


def draw() -> str:
    with schem.drawing() as d:
        xs_in = [STEP * i for i in (1, 2, 3)]
        x_out0 = xs_in[-1] + GAP
        xs_out = [x_out0, *(x_out0 + 1.0 + 1.9 * i for i in (1, 2, 3))]
        x_end = xs_out[-1] + STEP * 0.7
        elm.Dot(open=True).at((0, 0)).label("vin", loc="left")
        elm.Line().at((0, 0)).to((xs_in[-1], 0))
        for x, label in zip(xs_in, ("R1\n56 kΩ", "R2\n10 kΩ", "r_π"), strict=True):
            drop(x, elm.Resistor(), label)
        elm.Label().at((xs_in[-1] + 0.35, 0.4)).label("b")
        elm.Line().at((x_out0, 0)).to((x_end, 0))
        elm.Dot(open=True).at((x_end, 0)).label("vout", loc="right")
        elm.Label().at((x_out0 - 0.35, 0.4)).label("c")
        source = elm.SourceControlledI().down().at((x_out0, 0)).length(HEIGHT)
        source.label("g_m·v_be", loc="bottom")
        parts = ("r_o", "RC\n4,7 kΩ", "RL\n10 kΩ")
        for x, label in zip(xs_out[1:], parts, strict=True):
            drop(x, elm.Resistor(), label)
        elm.Line().at((0, -HEIGHT)).to((x_end, -HEIGHT))
        elm.Dot(open=True).at((0, -HEIGHT)).label("masa", loc="left")
        elm.Dot(open=True).at((x_end, -HEIGHT))
        elm.Ground().theta(0).at((STEP / 2, -HEIGHT))
        elm.Label().at((xs_in[-1], -HEIGHT - 0.5)).label(
            "e (a masa por CE)", fontsize=12, color=schem.GRAY,
        )
    return schem.to_svg(d)
