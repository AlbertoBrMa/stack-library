"""Capítulo 3: el doblador de tensión (un fijador seguido de un detector de pico)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        start = elm.Dot(open=True).label("ent", loc="left")
        elm.Capacitor().right().label("C1\n10 \N{MICRO SIGN}F")
        clamp = elm.Dot().label("f", loc="top")
        elm.Diode().right().label("D2")
        elm.Line().right(d.unit * 0.4)
        load = elm.Dot().label("sal", loc="top")
        elm.Line().right(d.unit)
        elm.Resistor().down().label("RL\n100 kΩ", loc="bottom")
        ret = elm.Line().left().tox(start.center)
        elm.Dot(open=True).label("0 V", loc="left")
        clamp_diode = elm.Diode().up().at((clamp.center[0], ret.end[1])).toy(clamp.center)
        clamp_diode.label("D1", loc="bottom")
        peak = elm.Capacitor().down().at(load.center).toy(ret.end)
        peak.label("C2\n10 \N{MICRO SIGN}F", loc="bottom")
        for x in (clamp.center[0], load.center[0]):
            elm.Dot().at((x, ret.end[1]))
        elm.Ground().theta(0).at((start.center[0] + 1, ret.end[1]))
    return schem.to_svg(d)
