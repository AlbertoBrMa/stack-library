"""Capítulo 1: el banco de la práctica: el motorreductor sube una masa y se miden V e I."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        fuente = elm.SourceV().up()
        elm.Line().right(1)
        elm.MeterA().right()
        elm.Line().right(1)
        top = d.here
        motor = elm.Motor().down()
        elm.Line().left().tox(fuente.start)
        elm.Line().right(2).at(top)
        elm.MeterV().down().toy(motor.end)
        elm.Line().left(2)
        x0, y0 = fuente.start
        elm.Label().at((x0 - 0.9, y0 + 1.5)).label("12 V")
        elm.Label().at((motor.center[0] - 0.9, motor.center[1])).label("M")
        elm.Label().at((x0 + 3.5, y0 - 0.9)).label(
            "M: motorreductor GM8224S026 con un carrete de 10 mm de radio", fontsize=12)
    return schem.to_svg(d)
