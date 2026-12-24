"""Capítulo 15: los símbolos de la bobina, sin núcleo y con núcleo (dos rayas encima)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

GAP = 6


def draw() -> str:
    with schem.drawing() as d:
        elm.Inductor().right().length(3).at((0, 0)).label("bobina", loc="bottom")
        core = elm.Inductor().right().length(3).at((GAP, 0)).label("con núcleo", loc="bottom")
        for y in (0.5, 0.7):
            elm.Line().right(1.6).at((core.center.x - 0.8, y))
    return schem.to_svg(d)
