"""Capítulo 12: los dos estados del buck, con el camino de la corriente de la bobina."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

GAP = 5.2  # separación vertical entre las dos vistas
SMALL = 12


def state(unit: float, y0: float, *, on: bool) -> None:
    """Un buck con el interruptor cerrado (`on`) o abierto; en azul, lo que conduce."""
    top = y0 + 3.0
    hot = schem.BLUE_LINE
    src_color = hot if on else schem.GRAY
    elm.SourceV().up().at((0, y0)).toy(top).color(src_color).label("Vin", loc="bottom")
    sw = elm.Switch(action="close" if on else "open").right().at((0, top)).tox(3.0)
    sw.color(src_color).label("S cerrado" if on else "S abierto", loc="top")
    node = elm.Dot().label("sw", loc="top")
    elm.Inductor().right(unit * 1.2).color(hot).label("L", loc="top")
    out = elm.Dot().color(hot).label("sal", loc="top")
    elm.Capacitor().down().toy(y0).color(hot).label("C", loc="bottom")
    elm.Line().right(2.2).at(out.center).color(hot)
    load = elm.Resistor().down().toy(y0).color(hot).label("R", loc="bottom")
    elm.Line().left().at(load.end).tox(node.center[0]).color(hot)
    elm.Line().left().tox(0).color(src_color)
    diode = elm.Diode().up().at((node.center[0], y0)).toy(top).color(schem.GRAY if on else hot)
    diode.label("D", loc="top")
    elm.Dot().at((node.center[0], y0))
    text = "vL = Vin \N{MINUS SIGN} Vsal: iL sube" if on else "vL = \N{MINUS SIGN}Vsal: iL baja"
    elm.Label().at((5.2, y0 - 1.0)).label(text, fontsize=SMALL, color=schem.BLUE_LINE)


def draw() -> str:
    with schem.drawing() as d:
        state(d.unit, GAP, on=True)
        state(d.unit, 0.0, on=False)
    return schem.to_svg(d)
