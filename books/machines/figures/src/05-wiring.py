"""Capítulo 5: conexión de la bobina: fuente limitada, interruptor, amperímetro y diodo."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        fuente = elm.SourceV().up()
        elm.Switch().right()
        elm.MeterA().right()
        elm.Line().right(1.5)
        top = d.here
        elm.Inductor2().down().length(1.5)
        elm.Resistor().down().length(1.5)
        bottom = d.here
        elm.Line().left().tox(fuente.start)
        elm.Line().right(2).at(top)
        elm.Diode().down().toy(bottom).reverse()
        elm.Line().left(2)
        x0, y0 = fuente.start
        elm.Label().at((x0 - 1.3, y0 + 1.5)).label("12 V")
        elm.Label().at((x0 - 1.3, y0 + 0.9)).label("≤ 0,5 A", fontsize=12)
        elm.Label().at((top[0] - 1.0, top[1] - 0.75)).label("L")
        elm.Label().at((top[0] - 1.2, top[1] - 2.25)).label("58 Ω")
        elm.Label().at((top[0] + 3.2, top[1] - 1.5)).label("1N4007")
    return schem.to_svg(d)
