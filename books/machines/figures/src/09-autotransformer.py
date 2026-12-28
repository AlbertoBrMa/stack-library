"""Capítulo 9: autotransformador reductor con las corrientes de cada tramo."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        elm.Dot(open=True).at((0, 6)).label("V1", loc="left")
        elm.Line().right(3).label("I1 →", loc="top")
        elm.Dot()
        elm.Inductor2(loops=3).down(2.5).label("serie\nN1 \N{MINUS SIGN} N2", loc="bottom").label(
            "I1 ↓", loc="top", fontsize=SMALL
        )
        tap = elm.Dot().label("toma", loc="left", fontsize=SMALL)
        elm.Inductor2(loops=4).down(3.5).label("común\nN2", loc="bottom").label(
            "I2 \N{MINUS SIGN} I1 ↑", loc="top", fontsize=SMALL
        )
        bottom = elm.Dot()
        elm.Line().left().tox(0)
        elm.Dot(open=True)
        elm.Line().right(3.5).at(tap.center).label("I2 →", loc="top")
        out = elm.Dot(open=True).label("V2", loc="top")
        elm.Resistor().down().at((out.center[0] + 1.5, out.center[1])).toy(bottom.center[1]).label(
            "carga", loc="bottom"
        )
        elm.Line().left().tox(bottom.center[0])
        elm.Line().right(1.5).at(out.center)
        elm.Label().at((0, bottom.center[1] - 1.2)).label(
            "un solo devanado: la entrada y la salida\n"
            "comparten el extremo común (sin aislamiento)",
            fontsize=SMALL, color=schem.GRAY, halign="left",
        )
    return schem.to_svg(d)
