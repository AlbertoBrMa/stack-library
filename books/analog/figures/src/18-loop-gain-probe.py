"""Capítulo 18: medir la ganancia de lazo con una bobina y un condensador enormes."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
MINUS = "\N{MINUS SIGN}"


def draw() -> str:
    with schem.drawing() as d:
        op = elm.Opamp(leads=True).right()
        op.label("MCP6002", loc="bottom", fontsize=SMALL)
        elm.Line().left(0.6).at(op.in2)
        elm.GroundSignal().theta(0).label("ref", loc="right", fontsize=SMALL)
        elm.Line().left(1.6).at(op.in1)
        f1 = elm.Dot().label("f1", loc="left", fontsize=SMALL)
        elm.Line().right(0.6).at(op.out)
        o1 = elm.Dot().label("o1", loc="bottom", fontsize=SMALL)
        elm.Line().right(0.8)
        elm.Dot(open=True).label(f"T = {MINUS}v(o1)", loc="right", fontsize=SMALL)
        elm.Line().up(2.0).at(o1.center)
        elm.Inductor2().left().tox(f1.center).label("L1  1 kH")
        elm.Line().down().toy(f1.center)
        elm.Capacitor().down().at(f1.center).length(2.6).label("C1\n1 kF", loc="top")
        elm.Dot().label("x", loc="right", fontsize=SMALL)
        elm.SourceSin().down().length(2.2).label("Vt\nac 1 V", loc="top")
        elm.Ground().theta(0)
    return schem.to_svg(d)
