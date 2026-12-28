"""Capítulo 21: el inversor trifásico de dos niveles, con el bus partido y el motor en estrella."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

MINUS = "\N{MINUS SIGN}"

SMALL = 12
TOP = 8.0
SWITCH = 1.8
LEG = 3.0  # separación entre semipuentes
X0 = 3.0  # primer semipuente
COIL_START = 11.0
NEUTRAL_X = 13.4
LEVELS = {"a": 5.0, "b": 4.0, "c": 3.0}  # altura del punto medio de cada semipuente


def leg(x: float, phase: str) -> None:
    """Un semipuente con dos interruptores y su punto medio, que sale hacia el motor."""
    elm.Switch().down().at((x, TOP)).length(SWITCH)
    elm.Label().at((x - 0.45, TOP - SWITCH / 2)).label(f"S{phase}+", halign="right", fontsize=SMALL)
    level = LEVELS[phase]
    elm.Line().down().toy(level)
    elm.Dot()
    elm.Line().down().toy(SWITCH)
    elm.Switch().down().length(SWITCH)
    elm.Label().at((x - 0.45, SWITCH / 2)).label(f"S{phase}{MINUS}", halign="right", fontsize=SMALL)
    elm.Line().right().at((x, level)).tox(COIL_START)
    elm.Label().at((COIL_START - 0.4, level + 0.3)).label(phase, fontsize=SMALL)
    elm.Inductor2(loops=3).right().at((COIL_START, level)).tox(NEUTRAL_X)


def draw() -> str:
    with schem.drawing() as d:
        elm.Line().right().at((0, TOP)).tox(X0 + 2 * LEG)
        elm.Line().right().at((0, 0)).tox(X0 + 2 * LEG)
        elm.Capacitor().down().at((0, TOP)).length(4.0)
        o = elm.Dot().label("O", loc="left")
        elm.Capacitor().down().at(o.center).length(4.0)
        elm.Label().at((-0.6, TOP)).label("+Vdc", halign="right")
        elm.Label().at((-0.6, 0)).label("0 V", halign="right")
        for k, phase in enumerate("abc"):
            leg(X0 + k * LEG, phase)
        elm.Line().down().at((NEUTRAL_X, LEVELS["a"])).toy(LEVELS["c"])
        elm.Dot().at((NEUTRAL_X, LEVELS["b"])).label("N", loc="right")
        elm.Label().at((COIL_START + 1.0, 1.6)).label(
            "motor en estrella:\nN no está unido a O", fontsize=SMALL, color=schem.GRAY
        )
    return schem.to_svg(d)
