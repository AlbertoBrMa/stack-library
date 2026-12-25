"""Capítulo 19: el compensador tipo III alrededor del amplificador de error."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        op = elm.Opamp(leads=True).right().anchor("in1").at((0, 0))
        op.label("AE", loc="center", ofst=(-0.4, 0))
        elm.Line().left(0.8).at(op.in1)
        fb = elm.Dot().label("fb", loc="bottom")
        # R1 desde Vout, con la rama R3 + C3 en paralelo por debajo.
        elm.Resistor().left().length(3.6).label("R1  10 kΩ", loc="top")
        vout = elm.Dot()
        elm.Line().left(0.8)
        elm.Dot(open=True).label("Vout", loc="left")
        elm.Line().down(1.4).at(vout.center)
        elm.Resistor().right(1.8).label("R3\n470 Ω", loc="bottom")
        elm.Capacitor().right().tox(fb.center).label("C3\n10 nF", loc="bottom")
        elm.Dot()
        # Rb de fb a masa: la otra mitad del divisor.
        elm.Line().down(2.6).at(fb.center)
        elm.Resistor().down().label("Rb\n10 kΩ", loc="bottom")
        elm.Ground().theta(0)
        # Entrada no inversora a Vref.
        elm.Line().down(1.2).at(op.in2)
        elm.Dot(open=True).label("Vref 2,5 V", loc="right")
        # Realimentación: R2 + C1 en paralelo con C2.
        elm.Line().right(0.8).at(op.out)
        out = elm.Dot()
        elm.Line().right(0.8)
        elm.Dot(open=True).label("vc", loc="right")
        elm.Line().up(1.6).at(fb.center)
        top1 = elm.Dot()
        elm.Resistor().right(2.0).label("R2  4,7 kΩ")
        elm.Capacitor().right().tox(out.center).label("C1  22 nF")
        corner = elm.Dot()
        elm.Line().down().toy(out.center)
        elm.Line().up(1.4).at(top1.center)
        elm.Capacitor().right().tox(corner.center).label("C2  680 pF")
        elm.Line().down().toy(corner.center)
    return schem.to_svg(d)
