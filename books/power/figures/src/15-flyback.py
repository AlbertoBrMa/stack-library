"""Capítulo 15: el flyback de 12 V a 5 V con su clamp RCD y la barrera de aislamiento."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem

MU = "\N{MICRO SIGN}"
SMALL = 12


Point = tuple[float, float]


def secondary(unit: float, s1: Point, s2: Point, top: float) -> None:
    """Secundario: s2 (con punto, abajo) a la masa aislada, s1 al diodo."""
    elm.Line().up().at(s1).toy(top)
    elm.Schottky().right(unit * 1.3).label("D2  DSS34", loc="top")
    out = elm.Dot().label("sal  5 V", loc="top")
    elm.Capacitor().down().toy(s2[1] - 0.6).label(f"Cout\n100 {MU}F", loc="bottom")
    elm.Line().right(2.0).at(out.center)
    load = elm.Resistor().down().toy(s2[1] - 0.6).label("carga\n10 Ω", loc="bottom")
    elm.Line().left().at(load.end).tox(s2[0])
    elm.Line().up().toy(s2[1])
    elm.Dot().at((out.center[0], s2[1] - 0.6))
    elm.Label().at((out.center[0], s2[1] - 1.0)).label("masa de salida (aislada)", fontsize=SMALL)


def clamp(drain: Point, vin_x: float, p1: Point, top: float) -> None:
    """Clamp RCD: del drenador por Dc a cl; Cc y Rc de cl a Vin."""
    elm.Line().left(1.6).at(drain)
    dc = elm.Schottky().up().toy(p1[1] - 0.2).label("Dc", loc="bottom")
    cl = elm.Dot().label("cl", loc="right")
    elm.Capacitor().up().at(cl.center).toy(top).label("Cc\n10 nF", loc="bottom")
    elm.Line().left().at(cl.center).tox(dc.end[0] - 1.6)
    elm.Resistor().up().toy(top).label("Rc\n1 kΩ", loc="top")
    elm.Line().right().tox(vin_x)


def draw() -> str:
    with schem.drawing() as d:
        t = elm.Transformer(t1=5, t2=5, core=True).at((6.0, 2.0)).anchor("p1")
        p1, p2, s1, s2 = t.p1, t.p2, t.s1, t.s2
        top = p1[1] + 1.5
        # Primario: Vin arriba, drenador abajo.
        elm.SourceV().up().at((0, p2[1] - 2.2)).toy(top).label("Vin\n12 V", loc="bottom")
        elm.Line().right().tox(1.6)
        cin = elm.Dot()
        elm.Capacitor().down().toy(p2[1] - 2.2).label(f"Cin\n22 {MU}F", loc="bottom")
        elm.Line().right().at(cin.center).tox(p1[0])
        vin = elm.Dot()
        elm.Line().down().toy(p1[1])
        elm.Line().down().at(p2).toy(p2[1] - 0.6)
        drain = elm.Dot().label("d", loc="left")
        q = elm.NFet().right().reverse().anchor("drain")
        elm.Line().down().at(q.source).toy(p2[1] - 2.2)
        elm.Line().left().tox(0)
        elm.Line().left(0.8).at(q.gate)
        elm.Dot(open=True).label("puerta\n0 / 5 V", loc="left", fontsize=SMALL)
        elm.Label().at((q.center[0] - 1.2, q.center[1] - 1.0)).label("M1 MIRLZ44N", fontsize=SMALL)
        elm.Dot().at((1.6, p2[1] - 2.2))
        elm.Ground().theta(0).at((0.8, p2[1] - 2.2))
        clamp(drain.center, vin.center[0], p1, top)
        secondary(d.unit, s1, s2, top)
        # Puntos de polaridad y barrera de aislamiento.
        elm.Dot(radius=0.09).at((p1[0] - 0.35, p1[1] - 0.1))
        elm.Dot(radius=0.09).at((s2[0] + 0.35, s2[1] + 0.1))
        mid = (p1[0] + s1[0]) / 2
        elm.Line().at((mid, top + 0.4)).to((mid, p2[1] - 1.1)).linestyle("--").color(schem.GRAY)
        elm.Label().at((mid, top + 0.75)).label("barrera", fontsize=SMALL, color=schem.GRAY)
        elm.Label().at((mid + 0.2, p2[1] - 1.6)).label(
            f"Lp = Ls = 100 {MU}H, k = 0,98", fontsize=SMALL, halign="left"
        )
    return schem.to_svg(d)
