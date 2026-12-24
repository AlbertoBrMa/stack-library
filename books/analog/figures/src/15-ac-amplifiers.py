"""Capítulo 15: no inversor e inversor con el MCP6002 a 5 V, sobre una masa virtual de 2,5 V."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12
MICRO = "\N{MICRO SIGN}"


def ref(at: Point) -> None:
    """Símbolo de la masa virtual (2,5 V)."""
    elm.GroundSignal().theta(0).at(at).label("ref", loc="right", fontsize=SMALL)


def non_inverting() -> None:
    """X1: la señal entra por v₊ y R_f1 y R_g1 devuelven a v₋ una fracción de la salida."""
    op = elm.Opamp(leads=True).right().flip().label("X1", loc="center", ofst=(-0.5, 0))
    elm.Line().left(1.8).at(op.in2)
    p1 = elm.Dot().label("p1", loc="top", fontsize=SMALL)
    elm.Capacitor().left().length(1.6).label(f"1 {MICRO}F")
    elm.Dot(open=True).label("ent", loc="left")
    elm.Resistor().down().length(2.6).at(p1.center).label("Rp\n100 kΩ", loc="top")
    ref(elm.Line().down(0.01).end)
    elm.Line().right(0.6).at(op.out)
    out = elm.Dot()
    elm.Line().right(0.8)
    elm.Dot(open=True).label("s1", loc="right")
    elm.Line().left(0.5).at(op.in1)
    n1 = elm.Dot().label("n1", loc="top", fontsize=SMALL)
    elm.Line().down(1.2).at(n1.center)
    corner = elm.Dot()
    elm.Resistor().right().tox(out.center).label("Rf1  100 kΩ", loc="bottom")
    elm.Line().up().toy(out.center)
    elm.Resistor().down().length(2.2).at(corner.center).label("Rg1\n10 kΩ", loc="bottom")
    ref(elm.Line().down(0.01).end)


def inverting(origin: Point) -> None:
    """X2: v₊ en la masa virtual; R2 lleva la señal a v₋ y R_f2 devuelve la salida."""
    op = elm.Opamp(leads=True).right().at(origin).anchor("in1")
    op.label("X2", loc="center", ofst=(-0.5, 0))
    elm.Line().left(0.6).at(op.in1)
    n2 = elm.Dot().label("n2", loc="bottom", fontsize=SMALL)
    elm.Resistor().left().length(2.2).label("R2  10 kΩ", loc="bottom")
    elm.Capacitor().left().length(1.6).label(f"1 {MICRO}F", loc="bottom")
    elm.Dot(open=True).label("ent", loc="left")
    elm.Line().left(0.6).at(op.in2)
    ref(elm.Line().down(0.6).end)
    elm.Line().right(0.6).at(op.out)
    out = elm.Dot()
    elm.Line().right(0.8)
    elm.Dot(open=True).label("s2", loc="right")
    elm.Line().up(1.6).at(out.center)
    elm.Resistor().left().tox(n2.center).label("Rf2  100 kΩ")
    elm.Line().down().toy(n2.center)


def virtual_ground(origin: Point) -> None:
    """Divisor de 10 k y 10 k desde +5 V, desacoplado con 10 uF: la masa virtual."""
    elm.Vdd().theta(0).at(origin).label("+5 V")
    title = Point((origin.x + 1.2, origin.y + 1.3))
    elm.Label().at(title).label("Masa virtual", color=schem.GRAY, fontsize=SMALL)
    elm.Resistor().down().at(origin).length(2.2).label("Ra\n10 kΩ", loc="top")
    node = elm.Dot()
    elm.Resistor().down().length(2.2).label("Rb\n10 kΩ", loc="top")
    elm.Ground().theta(0)
    elm.Line().right(1.6).at(node.center)
    top = elm.Dot()
    elm.Line().right(1.2)
    ref(elm.Line().down(0.01).end)
    cap = elm.Capacitor().down().at(top.center).length(2.2)
    cap.label(f"Cr\n10 {MICRO}F", loc="bottom")
    elm.Ground().theta(0)


def draw() -> str:
    with schem.drawing() as d:
        non_inverting()
        inverting(Point((0.6, -6.8)))
        virtual_ground(Point((10.0, 1.2)))
    return schem.to_svg(d)
