"""Capítulo 10: modelo del cuerpo de la IEC 60479-1 (piel, interior, piel) con calzado y suelo."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw
import schemdraw.elements as elm
from figures import schem

UNIT = 2.2


def skin(d: schemdraw.Drawing, name: str) -> None:
    """Piel: resistencia en paralelo con un condensador, hacia la derecha."""
    start = d.here
    elm.Resistor().right(UNIT).label(f"Rp {name}")
    end = d.here
    elm.Line().down(UNIT * 0.6).at(start)
    elm.Capacitor().right(UNIT).label(f"Cp {name}", loc="bottom")
    elm.Line().up(UNIT * 0.6)
    d.here = end


def draw() -> str:
    with schem.drawing() as d:
        d.config(unit=UNIT)
        elm.Dot(open=True).label("mano", loc="left")
        elm.Line().right(UNIT * 0.3)
        skin(d, "mano")
        elm.Line().right(UNIT * 0.2)
        elm.Resistor().right(UNIT).label("Zi interna")
        elm.Line().right(UNIT * 0.2)
        skin(d, "pies")
        elm.Line().right(UNIT * 0.3)
        elm.Resistor().down(UNIT).label("calzado", loc="bottom")
        elm.Resistor().down(UNIT).label("suelo, 3·\u03c1s por pie", loc="bottom")
        elm.Ground().theta(0)
        elm.Label().at((UNIT * 2.4, UNIT * 0.75)).label(
            "cuerpo: 1000 Ω convencionales (ITC-RAT-13)", color=schem.BLUE_LINE)
    return schem.to_svg(d)
