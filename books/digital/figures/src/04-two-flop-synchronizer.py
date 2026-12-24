"""Capítulo 4: el sincronizador de dos biestables D con el mismo reloj."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem


def draw() -> str:
    with schem.drawing() as d:
        ff1 = elm.DFlipFlop().label("FF1", loc="top")
        elm.Line().left(2.2).at(ff1.D)
        elm.Dot(open=True).label("señal\nexterna", loc="left")
        q1 = elm.Line().right(2.2).at(ff1.Q).label("q1", loc="top")
        ff2 = elm.DFlipFlop().anchor("D").at(q1.end).label("FF2", loc="top")
        elm.Line().right(1.6).at(ff2.Q).label("q2", loc="top")
        elm.Dot(open=True).label("a la lógica\n(síncrona)", loc="right")
        clock_y = ff1.CLK[1] - 1.4
        clk_x = ff1.CLK[0] - 0.8
        elm.Line().left().at(ff1.CLK).tox(clk_x)
        elm.Line().down().toy(clock_y)
        split = elm.Dot()
        elm.Line().left().tox(ff1.D[0] - 2.2)
        elm.Dot(open=True).label("reloj", loc="left")
        elm.Line().right().at(split.center).tox(ff2.CLK[0] - 0.8)
        elm.Line().up().toy(ff2.CLK)
        elm.Line().right().tox(ff2.CLK)
    return schem.to_svg(d)
