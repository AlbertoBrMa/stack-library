"""Capítulo 20: el generador como tres fuentes en estrella y el puente trifásico de diodos."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

SMALL = 12
TOP, BOTTOM = 8.0, 0.0
LEGS = (6.0, 8.0, 10.0)
PHASE_Y = (6.0, 4.0, 2.0)


def draw() -> str:
    with schem.drawing() as d:
        n = elm.Dot().at((0, 4.0)).label("N", loc="left")
        for name, y, x_leg in zip("ABC", PHASE_Y, LEGS, strict=True):
            start = n.center
            elm.Line().at(start).to((0.6, y))
            elm.SourceSin().right().at((0.6, y)).length(1.6).label(name, loc="top", fontsize=SMALL)
            elm.Resistor().right().length(1.6).label("71 m\N{OHM SIGN}", fontsize=SMALL)
            elm.Inductor2(loops=2).right().length(1.4).label("20 \N{MICRO SIGN}H", fontsize=SMALL)
            elm.Line().right().tox(x_leg)
            elm.Dot()
        for k, x in enumerate(LEGS):
            y = PHASE_Y[k]
            # Diodos junto al punto medio: los cables de las otras fases cruzan hilo, no diodos.
            elm.Diode().up().at((x, y)).length(1.2).label(f"D{k + 1}", loc="bottom", fontsize=SMALL)
            elm.Line().up().toy(TOP)
            elm.Line().up().at((x, BOTTOM)).toy(y - 1.2)
            elm.Diode().up().length(1.2).label(f"D{k + 4}", loc="bottom", fontsize=SMALL)
        elm.Line().right().at((LEGS[0], TOP)).tox(16.4)
        elm.Line().right().at((LEGS[0], BOTTOM)).tox(16.4)
        elm.Capacitor(polar=True).down().at((12.0, TOP)).toy(BOTTOM).label(
            "470 \N{MICRO SIGN}F", loc="bottom", fontsize=SMALL)
        elm.Resistor().down().at((14.4, TOP)).toy(BOTTOM).label("1 k\N{OHM SIGN}", loc="bottom",
                                                                 fontsize=SMALL)
        elm.Switch().down().at((16.4, TOP)).length(3.0)
        elm.Resistor().down().toy(BOTTOM).label("10 \N{OHM SIGN}", loc="bottom", fontsize=SMALL)
        elm.Label().at((16.8, TOP)).label("+", halign="left")
        elm.Label().at((16.8, BOTTOM)).label("\N{MINUS SIGN}", halign="left")
        elm.Label().at((2.4, -1.0)).label("el brushless: tres fem en estrella",
                                          fontsize=SMALL, color=schem.GRAY)
    return schem.to_svg(d)
