"""Capítulo 25: el puente trifásico de un motor brushless, con sus sensores Hall."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import math

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP = 8.0
LEG = 3.4  # separación entre semipuentes
MOTOR = (11.6, 4.4)  # punto neutro N
ARM = 2.6
BOTTOM_ARM = 270  # la fase C, hacia abajo


def leg(x: float, phase: str) -> None:
    """Un semipuente: el MOSFET de arriba, el de abajo y el punto medio hacia el motor."""
    high = elm.NFet().right().reverse().anchor("drain").at((x, TOP - 0.6))
    elm.Line().up().at(high.drain).toy(TOP)
    elm.Label().at((high.gate[0] - 0.15, high.gate[1])).label(
        phase + "H", halign="right", fontsize=SMALL
    )
    elm.Line().down().at(high.source).toy(4.0)
    elm.Dot()
    elm.Line().right(0.9)
    elm.Dot(open=True).label(phase, loc="right")
    low = elm.NFet().right().reverse().anchor("drain").at((x, 4.0))
    elm.Line().down().at(low.source).toy(0)
    elm.Label().at((low.gate[0] - 0.15, low.gate[1])).label(
        phase + "L", halign="right", fontsize=SMALL
    )


def draw() -> str:
    with schem.drawing() as d:
        for k, phase in enumerate("ABC"):
            leg(k * LEG, phase)
        elm.Line().right().at((-1.2, TOP)).tox(2 * LEG + 0.2)
        elm.Label().at((-1.5, TOP)).label("VM", halign="right")
        elm.Line().right().at((-1.2, 0)).tox(2 * LEG + 0.2)
        elm.Ground().theta(0).at((-1.2, 0))
        n = elm.Dot().at(MOTOR).label("N", loc="bottom")
        for phase, angle in (("A", 150), ("B", 30), ("C", BOTTOM_ARM)):
            rad = math.radians(angle)
            end = (MOTOR[0] + ARM * math.cos(rad), MOTOR[1] + ARM * math.sin(rad))
            elm.Inductor2(loops=3).at(n.center).to(end)
            elm.Dot(open=True).at(end).label(phase, loc="top" if angle != BOTTOM_ARM else "bottom")
        for k, name in enumerate(("H1", "H2", "H3")):
            hall = math.radians(90 + 120 * k)
            pos = (MOTOR[0] + 1.3 * math.cos(hall), MOTOR[1] + 1.3 * math.sin(hall))
            elm.Label().at(pos).label(name, fontsize=SMALL, color=schem.BLUE_LINE)
        elm.Label().at((MOTOR[0], MOTOR[1] - 3.6)).label(
            "motor en estrella;\nH1 a H3: sensores Hall", fontsize=SMALL, color=schem.GRAY
        )
        elm.Label().at((LEG, -1.4)).label(
            "las seis puertas (AH … CL) las mueven los drivers,\n"
            "y el microcontrolador elige el paso según H1, H2 y H3",
            fontsize=SMALL,
            color=schem.GRAY,
        )
    return schem.to_svg(d)
