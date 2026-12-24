"""Capítulo 26: el símbolo del transistor NPN, con colector, base y emisor (flecha hacia fuera)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12


def draw() -> str:
    with schem.drawing() as d:
        q = elm.BjtNpn(circle=True).at((0, 0))
        elm.Line().up(0.8).at(q.collector)
        elm.Label().label("colector (C)", loc="top")
        elm.Line().down(0.8).at(q.emitter)
        elm.Label().label("emisor (E)", loc="bottom")
        elm.Line().left(1).at(q.base)
        elm.Label().label("base (B)", loc="left", halign="right")
        elm.Label().at((q.emitter.x + 0.6, q.emitter.y + 0.6)).label(
            "NPN: la flecha del emisor\napunta hacia fuera", halign="left", fontsize=SMALL,
            color=schem.GRAY,
        )
    return schem.to_svg(d)
