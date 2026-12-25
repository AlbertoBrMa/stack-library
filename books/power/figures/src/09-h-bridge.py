"""Capítulo 9: el puente H con dos MIRF9540N arriba, dos MIRLZ44N abajo y el motor en medio."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

from typing import Literal

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP = 8.0
MID = 4.0
X_LEFT = 3.0
X_RIGHT = 10.0
GATE_DX = 1.37
DIODE_DX = 1.0


def leg(x: float, side: int, names: tuple[str, str], drives: tuple[str, str]) -> None:
    """Una rama: P arriba y N abajo con sus diodos de cuerpo; side = -1 izquierda, +1 derecha."""
    gx = x + side * GATE_DX
    if side < 0:
        top = elm.PFet().right().reverse().anchor("gate").at((gx, MID + 2.0))
        bot = elm.NFet().right().reverse().anchor("gate").at((gx, MID - 2.0))
    else:
        top = elm.PFet().right().anchor("gate").at((gx, MID + 2.0))
        bot = elm.NFet().right().anchor("gate").at((gx, MID - 2.0))
    elm.Line().up().at(top.source).toy(TOP)
    elm.Line().down().at(top.drain).toy(MID)
    elm.Line().up().at(bot.drain).toy(MID)
    elm.Line().down().at(bot.source).toy(0)
    halign: Literal["left", "right"] = "right" if side < 0 else "left"
    for name, y in ((names[0], MID + 2.0), (names[1], MID - 2.0)):
        elm.Label().at((gx + side * 0.2, y + 0.9)).label(name, halign=halign, fontsize=SMALL)
    for drive, y in zip(drives, (MID + 2.0, MID - 2.0), strict=True):
        elm.Line().at((gx, y)).length(0.5).theta(0 if side > 0 else 180)
        elm.Label().at((gx + side * 0.6, y - 0.5)).label(drive, halign=halign, fontsize=SMALL)
    dx = x - side * DIODE_DX
    elm.Line().at((x, TOP - 0.6)).tox(dx)
    elm.Diode().up().at((dx, MID)).toy(TOP - 0.6)
    elm.Diode().up().at((dx, 0.6)).toy(MID)
    elm.Line().at((dx, 0.6)).tox(x)
    elm.Dot().at((dx, MID))


def draw() -> str:
    with schem.drawing() as d:
        leg(X_LEFT, -1, ("QA  MIRF9540N", "QC  MIRLZ44N"), ("driver\ncap. 8", "0/5 V"))
        leg(X_RIGHT, 1, ("QB  MIRF9540N", "QD  MIRLZ44N"), ("driver\ncap. 8", "0/5 V"))
        elm.Line().at((X_LEFT, TOP)).tox(X_RIGHT)
        elm.Vdd().theta(0).at(((X_LEFT + X_RIGHT) / 2, TOP)).label("Vin  12 V")
        elm.Line().at((X_LEFT, 0)).tox(X_RIGHT)
        elm.Ground().theta(0).at(((X_LEFT + X_RIGHT) / 2, 0))
        a = elm.Dot().at((X_LEFT, MID)).label("A", loc="left", ofst=(-0.1, 0.2))
        elm.Dot().at((X_RIGHT, MID)).label("B", loc="right", ofst=(0.1, 0.2))
        elm.Line().right(1.6).at(a.center)
        elm.Motor().right(X_RIGHT - X_LEFT - 3.2).label("M", loc="top")
        elm.Line().right(1.6)
    return schem.to_svg(d)
