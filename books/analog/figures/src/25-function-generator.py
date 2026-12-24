"""Capítulo 25: el generador de funciones completo (Wien, masa virtual, Schmitt e integrador)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12
MICRO = "\N{MICRO SIGN}"


def ref(at: Point) -> None:
    """Símbolo de la masa virtual de 2,5 V que da A4."""
    elm.GroundSignal().theta(0).at(at).label("ref", loc="right", fontsize=SMALL)


def title(at: Point, text: str) -> None:
    elm.Label().at(at).label(text, color=schem.GRAY, fontsize=SMALL, halign="left")


def opamp_label(op: elm.Element, name: str) -> None:
    op.label(name, loc="center", ofst=(-0.4, 0), fontsize=SMALL)


def wien() -> None:
    """A1: red de Wien (R1-C1 en serie, R2 y C2 en paralelo) y ganancia con diodos."""
    op = elm.Opamp(leads=True).right().flip()
    opamp_label(op, "A1")
    elm.Line().left(3.0).at(op.in2)
    inp = elm.Dot().label("inp", loc="bottom", ofst=(0.45, 0), fontsize=SMALL)
    elm.Line().down(0.6).at(inp.center)
    j = elm.Dot()
    elm.Line().left(0.7).at(j.center)
    elm.Resistor().down().length(2.2).label("R2\n16 kΩ", loc="top")
    left_end = elm.Line().right(0.7)
    elm.Line().right(0.7).at(j.center)
    elm.Capacitor().down().length(2.2).label("C2\n10 nF", loc="bottom")
    elm.Line().left(0.7)
    bottom = elm.Dot().at(left_end.end)
    ref(elm.Line().down(0.6).at(bottom.center).end)
    elm.Capacitor().left().length(2.0).at(inp.center).label("C1  10 nF")
    elm.Dot().label("a", loc="bottom", fontsize=SMALL)
    r1 = elm.Resistor().left().length(2.2).label("R1  16 kΩ")
    elm.Line().right(0.6).at(op.out)
    out = elm.Dot()
    elm.Line().right(0.8)
    elm.Dot(open=True).label("sen", loc="right")
    elm.Line().up().at(r1.end).toy(inp.center.y + 1.8)
    elm.Line().right().tox(out.center)
    elm.Line().down().toy(out.center)
    gain_network(op, out.center)


def gain_network(op: elm.Element, out: Point) -> None:
    """Ra y Rb de sen a fb, los diodos en antiparalelo sobre Rb y Rg de fb a ref."""
    elm.Line().left(0.6).at(op.in1)
    elm.Line().down(3.4)
    fb = elm.Dot().label("fb", loc="left", fontsize=SMALL)
    elm.Line().down(0.6).at(fb.center)
    elm.Resistor().down().length(2.0).label("Rg\n10 kΩ", loc="top")
    ref(elm.Line().down(0.01).end)
    elm.Line().down().at(out).toy(fb.center)
    elm.Resistor().left().length(2.4).label("Ra  11 kΩ", loc="bottom")
    m = elm.Dot().label("m", loc="bottom", fontsize=SMALL)
    elm.Resistor().left().tox(fb.center).label("Rb  10 kΩ", loc="bottom")
    elm.Line().up(2.0).at(m.center)
    # D1 conduce de m a fb y D2 de fb a m: en antiparalelo sobre Rb.
    low_fb, low_m = fb.center + Point((0, 1.0)), m.center + Point((0, 1.0))
    high_fb, high_m = fb.center + Point((0, 2.0)), m.center + Point((0, 2.0))
    elm.Diode().left().at(low_m).to(low_fb).label("D1", loc="top", fontsize=SMALL)
    elm.Diode().right().at(high_fb).to(high_m).label("D2", loc="top", fontsize=SMALL)
    for point in (low_fb, low_m, high_fb):
        elm.Dot().at(point)


def virtual_ground(origin: Point) -> None:
    """A4: divisor de 10 k y 10 k desde 5 V, filtrado con Cd, y un seguidor que da ref."""
    title(origin + Point((-1.4, 1.5)), "Masa virtual (A4)")
    elm.Vdd().theta(0).at(origin).label("5 V")
    elm.Resistor().down().at(origin).length(2.0).label("Rd1\n10 kΩ", loc="top")
    d = elm.Dot().label("d", loc="top", ofst=(0.3, 0), fontsize=SMALL)
    elm.Resistor().down().length(2.0).label("Rd2\n10 kΩ", loc="top")
    elm.Ground().theta(0)
    elm.Line().right(1.2).at(d.center)
    cap_top = elm.Dot()
    elm.Capacitor(polar=True).down().length(2.0).label(f"Cd\n10 {MICRO}F", loc="bottom")
    elm.Ground().theta(0)
    op = elm.Opamp(leads=True).right().flip().at(cap_top.center + Point((2.6, 0))).anchor("in2")
    opamp_label(op, "A4")
    elm.Line().at(cap_top.center).to(op.in2)
    elm.Line().right(0.5).at(op.out)
    out = elm.Dot()
    elm.Line().right(0.6)
    elm.Dot(open=True).label("ref", loc="right")
    elm.Line().left(0.4).at(op.in1)
    elm.Line().down(1.0)
    elm.Line().right().tox(out.center)
    elm.Line().up().toy(out.center)


def square_triangle(origin: Point) -> None:
    """A2, Schmitt no inversor, y A3, integrador inversor, persiguiéndose en lazo."""
    title(origin + Point((-3.6, 2.9)), "Cuadrada y triangular (A2 Schmitt, A3 integrador)")
    schmitt = elm.Opamp(leads=True).right().flip().at(origin).anchor("in2")
    opamp_label(schmitt, "A2")
    elm.Line().left(0.8).at(schmitt.in2)
    s_node = elm.Dot().label("s", loc="bottom", fontsize=SMALL)
    r1 = elm.Resistor().left().length(2.2).label("R1  10 kΩ")
    elm.Line().left(0.5).at(schmitt.in1)
    ref(elm.Line().down(0.7).end)
    elm.Line().right(0.6).at(schmitt.out)
    cua = elm.Dot().label("cua", loc="bottom", fontsize=SMALL)
    elm.Line().up(1.9).at(cua.center)
    elm.Resistor().left().tox(s_node.center).label("R2  22 kΩ")
    elm.Line().down().toy(s_node.center)
    elm.Resistor().right().length(2.4).at(cua.center).label("Ri  56 kΩ", loc="bottom")
    n = elm.Dot().label("n", loc="bottom", fontsize=SMALL)
    integrator = elm.Opamp(leads=True).right().at(n.center + Point((0.6, 0))).anchor("in1")
    opamp_label(integrator, "A3")
    elm.Line().at(n.center).to(integrator.in1)
    elm.Line().left(0.5).at(integrator.in2)
    ref(elm.Line().down(0.6).end)
    elm.Line().right(0.6).at(integrator.out)
    tri = elm.Dot()
    elm.Line().right(0.8)
    elm.Dot(open=True).label("tri", loc="right")
    elm.Line().up(1.6).at(n.center)
    elm.Capacitor().right().tox(tri.center).label("Ci  10 nF")
    elm.Line().down().toy(tri.center)
    # La triangular vuelve a la entrada del Schmitt por R1.
    low = integrator.in2.y - 2.0
    elm.Line().down().at(tri.center).toy(low)
    elm.Line().left().tox(r1.end.x - 0.4)
    elm.Line().up().toy(r1.end.y)
    elm.Line().right().tox(r1.end.x)


def draw() -> str:
    with schem.drawing() as dr:
        wien()
        title(Point((-8.0, 3.3)), "Oscilador de Wien (A1)")
        virtual_ground(Point((-6.6, 9.1)))
        square_triangle(Point((-4.4, -11.2)))
    return schem.to_svg(dr)
