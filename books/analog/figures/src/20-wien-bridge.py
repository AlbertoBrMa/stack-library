"""Capítulo 20: el oscilador de puente de Wien con el MCP6002 a 5 V (ganancia 3 sin invertir)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12


def ref(at: Point) -> None:
    """Símbolo de la masa virtual (2,5 V)."""
    elm.GroundSignal().theta(0).at(at).label("ref", loc="right", fontsize=SMALL)


def draw() -> str:
    with schem.drawing() as d:
        op = elm.Opamp(leads=True).right().flip()
        op.label("MCP6002", loc="bottom", fontsize=SMALL)
        elm.Line().left(3.0).at(op.in2)
        p = elm.Dot().label("p", loc="top", fontsize=SMALL)
        # Rama paralelo: Rp y Cp de p a la masa virtual.
        elm.Line().down(0.6).at(p.center)
        j = elm.Dot()
        elm.Line().left(0.7).at(j.center)
        elm.Resistor().down().length(2.2).label("Rp\n10 kΩ", loc="top")
        left_end = elm.Line().right(0.7)
        elm.Line().right(0.7).at(j.center)
        elm.Capacitor().down().length(2.2).label("Cp\n15 nF", loc="bottom")
        elm.Line().left(0.7)
        bottom = elm.Dot().at(left_end.end)
        ref(elm.Line().down(0.6).at(bottom.center).end)
        # Rama serie: Rs y Cs de la salida a p.
        elm.Capacitor().left().length(2.0).at(p.center).label("Cs  15 nF")
        elm.Dot().label("a", loc="bottom", fontsize=SMALL)
        rs = elm.Resistor().left().length(2.2).label("Rs  10 kΩ")
        elm.Line().right(0.6).at(op.out)
        out = elm.Dot()
        elm.Line().right(0.8)
        elm.Dot(open=True).label("out", loc="right")
        top_y = p.center.y + 1.8
        elm.Line().up().at(rs.end).toy(top_y)
        elm.Line().right().tox(out.center)
        elm.Line().down().toy(out.center)
        # Realimentación negativa: Rf de la salida a n y Rg de n a la masa virtual.
        elm.Line().left(0.6).at(op.in1)
        elm.Line().down(2.0)
        n = elm.Dot().label("n", loc="left", fontsize=SMALL)
        elm.Resistor().down().length(2.0).at(n.center).label("Rg\n10 kΩ", loc="bottom")
        ref(elm.Line().down(0.01).end)
        elm.Line().down().at(out.center).toy(n.center)
        elm.Resistor().left().tox(n.center).label("Rf = 2·Rg", loc="bottom")
    return schem.to_svg(d)
