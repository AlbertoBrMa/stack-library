"""Capítulo 16: el amplificador de instrumentación de tres operacionales (ganancia 21)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12
GAP = 5.0  # distancia vertical entre las salidas de XB (arriba) y XA (abajo)


def ref(at: Point) -> None:
    """Símbolo de la tensión de referencia v_ref (2,5 V)."""
    elm.GroundSignal().theta(0).at(at).label("ref", loc="right", fontsize=SMALL)


def first_stage() -> tuple[Point, Point]:
    """XB arriba (v₋) y XA abajo (v₊), con Rg entre sus entradas inversoras; da ob y oa."""
    xb = elm.Opamp(leads=True).right().flip().label("XB", loc="center", ofst=(-0.5, 0))
    xa = elm.Opamp(leads=True).right().at(Point((xb.out.x, xb.out.y - GAP))).anchor("out")
    xa.label("XA", loc="center", ofst=(-0.5, 0))
    elm.Line().left(1).at(xb.in2)
    elm.Dot(open=True).label("v₋", loc="left")
    elm.Line().left(1).at(xa.in2)
    elm.Dot(open=True).label("v₊", loc="left")
    elm.Line().left(0.5).at(xb.in1)
    elm.Line().down(0.7)
    nb = elm.Dot().label("nb", loc="left", fontsize=SMALL)
    elm.Line().left(0.5).at(xa.in1)
    elm.Line().up(0.7)
    na = elm.Dot().label("na", loc="left", fontsize=SMALL)
    elm.Resistor().down().at(nb.center).to(na.center).label("Rg\n1 kΩ", loc="top")
    elm.Line().right(0.6).at(xb.out)
    ob = elm.Dot().label("ob", loc="top", fontsize=SMALL)
    elm.Line().right(0.6).at(xa.out)
    oa = elm.Dot().label("oa", loc="bottom", fontsize=SMALL)
    elm.Resistor().right().at(nb.center).tox(ob.center).label("Rfb  10 kΩ", loc="bottom")
    elm.Line().up().toy(ob.center)
    elm.Resistor().right().at(na.center).tox(oa.center).label("Rfa  10 kΩ")
    elm.Line().down().toy(oa.center)
    return Point((ob.center.x, ob.center.y)), Point((oa.center.x, oa.center.y))


def second_stage(ob: Point, oa: Point) -> None:
    """Diferencial de ganancia 1 referido a v_ref."""
    mid = (ob.y + oa.y) / 2
    xc = elm.Opamp(leads=True).right().at(Point((ob.x + 5.4, mid))).anchor("center")
    xc.label("XC", loc="center", ofst=(-0.5, 0))
    elm.Line().left(0.8).at(xc.in1)
    c = elm.Dot().label("c", loc="bottom", fontsize=SMALL)
    elm.Line().left(0.8).at(xc.in2)
    dd = elm.Dot().label("d", loc="top", fontsize=SMALL)
    elm.Line().up().at(c.center).toy(ob)
    elm.Resistor().left().tox(ob).label("R5  10 kΩ")
    elm.Line().down().at(dd.center).toy(oa)
    elm.Resistor().left().tox(oa).label("R7  10 kΩ", loc="bottom")
    elm.Line().right(0.6).at(xc.out)
    out = elm.Dot()
    elm.Line().right(0.8)
    elm.Dot(open=True).label("si", loc="right")
    elm.Line().up().at(out.center).toy(ob + Point((0, 0.9)))
    elm.Resistor().left().tox(c.center).label("R6  10 kΩ")
    elm.Line().down().toy(ob)
    elm.Dot().at(Point((c.center.x, ob.y)))
    bottom = Point((dd.center.x, oa.y))
    elm.Dot().at(bottom)
    elm.Resistor().down().at(bottom).length(2).label("R8\n10 kΩ", loc="bottom")
    ref(elm.Line().down(0.01).end)


def draw() -> str:
    with schem.drawing() as d:
        ob, oa = first_stage()
        second_stage(ob, oa)
    return schem.to_svg(d)
