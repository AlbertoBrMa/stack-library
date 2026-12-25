"""Piezas repetidas en los esquemas del libro *Circuitos*: la pila con su signo y las corrientes.

Se dibujan dentro de un `schem.drawing()` abierto, como cualquier elemento de schemdraw.
"""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from schemdraw.util import Point

from figures.style import SMALL_SIZE

# Del centro de la pila a la raya larga de arriba, y un poco a la derecha.
PLUS_OFFSET = Point((0.45, 0.45))


def battery(label: str, length: float = 4.5, *, loc: str = "top") -> elm.Element:
    """Pila hacia arriba desde el punto actual: la raya larga (el +) arriba, marcada con «+»."""
    cell: elm.Element = elm.Battery().up().length(length).reverse().label(label, loc=loc)
    side = -1 if loc == "bottom" else 1
    plus = Point((PLUS_OFFSET.x * side, PLUS_OFFSET.y))
    elm.Label().at(cell.center + plus).label("+", fontsize=SMALL_SIZE)
    return cell


def current(line: elm.Element, label: str, *, loc: str = "top", reverse: bool = False) -> None:
    """Flecha de corriente sobre un cable, en su sentido de dibujo (o al revés con `reverse`)."""
    arrow = elm.CurrentLabelInline(direction="out" if reverse else "in", ofst=0)
    arrow.at(line).label(label, loc=loc, fontsize=SMALL_SIZE)
