"""Capítulo 26: la fábrica con variadores y su batería de condensadores en la barra B0."""

from figures import grid_oneline as g
from figures.grid_model_feeder import NODE_LOAD_MVA, SPAN_KM
from figures.grid_renewables import capacitor_extra, reference_feeder
from figures.plot_axes import decimal
from figures.style import BLUE, SMALL_SIZE
from figures.svg import Canvas, Point, TextStyle

X = 260.0
FACTORY_X = 470.0


def factory(c: Canvas, b0: Point) -> None:
    y = b0[1]
    c.line([(b0[0] + 40, y), (FACTORY_X, y)])
    g.load(c, FACTORY_X, y, "")
    style = TextStyle(size=SMALL_SIZE, anchor="middle", color=BLUE)
    c.text(FACTORY_X, y + 46, "fábrica: 5 MW de", style)
    c.text(FACTORY_X, y + 62, "variadores de seis pulsos", style)
    c.text(FACTORY_X, y + 78, "inyecta los armónicos 5, 7, 11, 13", style)


def draw() -> str:
    c = Canvas(640, 540)
    feeder = reference_feeder(
        c, X, 10, extras={0: capacitor_extra("4 Mvar")},
        notes={6: f"tramos de {SPAN_KM:g} km; {decimal(NODE_LOAD_MVA.real)} MW en cada nudo"},
    )
    factory(c, feeder.buses[0])
    return c.render()
