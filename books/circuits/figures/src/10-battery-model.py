"""Capítulo 10: el modelo de una pila, fuente ideal E con su resistencia interna r, y una carga."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

HEIGHT = 4.5
LEAD = 2.2


def draw() -> str:
    with schem.drawing() as d:
        source = elm.SourceV().up().length(HEIGHT).label("E")
        r = elm.Resistor().right().length(3).label("r")
        elm.Line().right(LEAD)
        plus = elm.Dot()
        elm.Line().right(LEAD)
        load = elm.Resistor().down().length(HEIGHT).label("carga R", loc="bottom")
        elm.Line().left(LEAD)
        minus = elm.Dot()
        elm.Line().left(LEAD)
        bottom = elm.Line().left().tox(source.start)
        box = elm.EncircleBox([source, r, bottom], padx=0.8, pady=0.8, includelabels=False)
        box.linestyle("--").color(schem.GRAY).label("pila", loc="bottom", color=schem.GRAY)
        elm.Label().at(plus.center).label("(+) borne", loc="top")
        elm.Label().at(minus.center).label("(\N{MINUS SIGN}) borne", loc="bottom")
        elm.Label().at((load.center.x + 2.4, load.center.y)).label(
            "V = E · R / (R + r)", halign="left",
        )
    return schem.to_svg(d)
