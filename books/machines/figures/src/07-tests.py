"""Capítulo 7: montajes de los ensayos de vacío (arriba) y de cortocircuito (abajo)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
X_TRANSFORMER = 10.5


def bench(y: float, source: str, left: str, right: str, title: str, *, short: bool) -> None:
    """Fuente, amperímetro y vatímetro hacia un devanado; el otro abierto o puenteado."""
    t = elm.Transformer(t1=10, t2=10).at((X_TRANSFORMER, y)).anchor("p1")
    top, low = y, t.p2[1]
    elm.SourceSin().up().at((0, low)).toy(top).label(source, loc="bottom")
    elm.MeterA().right()
    elm.Source().right().label("W", loc="center").label("vatímetro", loc="top", fontsize=SMALL)
    elm.Line().right(0.8)
    node = elm.Dot()
    elm.Line().right().tox(t.p1[0])
    elm.Line().left().at(t.p2).tox(0)
    elm.MeterV().down().at(node.center).toy(low)
    elm.Dot()
    mid = (top + low) / 2
    elm.Label().at((t.p1[0] - 0.4, mid)).label(left, fontsize=SMALL, halign="right")
    elm.Label().at((t.s1[0] + 0.4, mid)).label(right, fontsize=SMALL, halign="left")
    if short:
        elm.Line().right(2.0).at(t.s1)
        elm.Line().down().toy(t.s2[1]).linewidth(4)
        elm.Line().left().tox(t.s2[0])
        note = "cortocircuito"
    else:
        elm.Line().right(1.0).at(t.s1)
        elm.Dot(open=True)
        elm.Line().right(1.0).at(t.s2)
        elm.Dot(open=True)
        note = "abierto"
    elm.Label().at((t.s1[0] + 2.4, mid)).label(note, fontsize=SMALL, halign="left")
    elm.Label().at((0, top + 1.3)).label(title, halign="left")


def draw() -> str:
    with schem.drawing() as d:
        bench(9.0, "400 V\nnominal", "baja", "alta", "Ensayo de vacío: mide I0 y P0", short=False)
        bench(2.5, "regulable\nhasta Vcc", "alta", "baja",
              "Ensayo de cortocircuito: mide Vcc y Pcc con In", short=True)
    return schem.to_svg(d)
