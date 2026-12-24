"""Capítulo 4: el TL431 como zener ajustable, con el divisor R1-R2 desde el cátodo a ref."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        start = elm.Dot(open=True).label("ent", loc="left")
        elm.Resistor().right().label("R3\n(desde la alimentación)", loc="top")
        cathode = elm.Dot()
        elm.Line().right(d.unit * 1.2)
        divider = elm.Dot()
        elm.Line().right(d.unit * 0.6)
        elm.Dot(open=True).label("sal (cátodo, V_KA)", loc="right")
        r1 = elm.Resistor().down().at(divider.center).length(d.unit * 0.9)
        r1.label("R1\n6,49 kΩ", loc="bottom")
        ref = elm.Dot()
        elm.Resistor().down().length(d.unit * 0.9).label("R2\n10 kΩ", loc="bottom")
        ret = elm.Dot()
        elm.Line().left().tox(start.center)
        elm.Dot(open=True).label("0 V", loc="left")
        tl = elm.Zener().down().at(cathode.center).toy(ret.center).reverse()
        elm.Label().at((tl.center[0] - 0.5, tl.center[1])).label("TL431", halign="right")
        elm.Dot().at(tl.end)
        elm.Line().left().at(ref.center).tox(tl.center)
        elm.Label().at(((cathode.center[0] + divider.center[0]) / 2, ref.center[1] + 0.3)).label(
            "ref", fontsize=12,
        )
        elm.Ground().theta(0).at((start.center[0] + 1, ret.center[1]))
        del r1
    return schem.to_svg(d)
