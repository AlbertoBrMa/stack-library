"""Capítulo 12: las cuatro excitaciones de una máquina de continua."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw
import schemdraw.elements as elm
from figures import schem

H = 3.0        # alto de cada esquema
DX = 8.5       # separación horizontal entre columnas
DY = 5.5       # separación vertical entre filas
SMALL = 12


def armature(d: schemdraw.Drawing, x: float, y0: float) -> None:
    """Inducido con su resistencia, de (x, y0 + H) a (x, y0)."""
    d.add(elm.Resistor().down().at((x, y0 + H)).length(H / 2).label("Ra", loc="bottom"))
    d.add(elm.Motor().down().length(H / 2).label("A", loc="bottom"))


def title(d: schemdraw.Drawing, x: float, y: float, text: str) -> None:
    d.add(elm.Label().at((x, y)).label(text, fontsize=14, halign="left", valign="center"))


def independent(d: schemdraw.Drawing, x: float, y: float) -> None:
    title(d, x, y + H + 1.1, "Independiente")
    d.add(elm.SourceV().up().at((x, y)).length(H).label("V", loc="bottom"))
    d.add(elm.Line().right(2.0).at((x, y + H)))
    armature(d, x + 2.0, y)
    d.add(elm.Line().left(2.0).at((x + 2.0, y)))
    d.add(elm.SourceV().up().at((x + 4.0, y)).length(H).label("Vf", loc="bottom"))
    d.add(elm.Line().right(2.0).at((x + 4.0, y + H)))
    d.add(elm.Inductor2(loops=4).down().length(H).label("F", loc="bottom", color=schem.BLUE_LINE)
          .color(schem.BLUE_LINE))
    d.add(elm.Line().left(2.0).at((x + 6.0, y)))


def shunt(d: schemdraw.Drawing, x: float, y: float) -> None:
    title(d, x, y + H + 1.3, "Derivación")
    d.add(elm.SourceV().up().at((x, y)).length(H).label("V", loc="bottom"))
    d.add(elm.Line().right(4.0).at((x, y + H)))
    d.add(elm.Line().right(4.0).at((x, y)))
    armature(d, x + 2.0, y)
    d.add(elm.Resistor().down().at((x + 4.0, y + H)).length(H / 2).label("Rf", loc="bottom"))
    d.add(elm.Inductor2(loops=4).down().length(H / 2).label("F", loc="bottom")
          .color(schem.BLUE_LINE))


def series(d: schemdraw.Drawing, x: float, y: float) -> None:
    title(d, x, y + H + 1.3, "Serie")
    d.add(elm.SourceV().up().at((x, y)).length(H).label("V", loc="bottom"))
    d.add(elm.Inductor2(loops=2).right().at((x, y + H)).length(3.0).label("S", loc="top")
          .color(schem.ORANGE))
    armature(d, x + 3.0, y)
    d.add(elm.Line().left(3.0).at((x + 3.0, y)))


def compound(d: schemdraw.Drawing, x: float, y: float) -> None:
    title(d, x, y + H + 1.3, "Compuesta")
    d.add(elm.SourceV().up().at((x, y)).length(H).label("V", loc="bottom"))
    d.add(elm.Inductor2(loops=2).right().at((x, y + H)).length(2.5).label("S", loc="top")
          .color(schem.ORANGE))
    d.add(elm.Line().right(2.0))
    armature(d, x + 2.5, y)
    d.add(elm.Inductor2(loops=4).down().at((x + 4.5, y + H)).length(H).label("F", loc="bottom")
          .color(schem.BLUE_LINE))
    d.add(elm.Line().left(4.5).at((x + 4.5, y)))


def draw() -> str:
    with schem.drawing() as d:
        independent(d, 0, DY)
        shunt(d, DX, DY)
        series(d, 0, 0)
        compound(d, DX, 0)
    return schem.to_svg(d)
