"""Amplificador de instrumentación de la báscula (libro analog, capítulos 26 y 28).

Dibuja con schemdraw, dentro de un `schem.drawing()` abierto, la etapa que comparten los dos
capítulos: A1 y A2 con R5, RG y R6; el diferencial A3 con R7, R8, R9 y R10 (y, si se pide,
C9 y C10 de filtro); y la referencia de 0,495 V con R11, R12 y el seguidor A4.
"""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

from dataclasses import dataclass

import schemdraw.elements as elm
from schemdraw.util import Point

from figures.style import SMALL_SIZE

MICRO = "\N{MICRO SIGN}"
GAP = 5.0  # distancia vertical entre las salidas de A2 (arriba) y A1 (abajo)


@dataclass(frozen=True)
class InaPoints:
    """Puntos de la etapa para seguir dibujando desde fuera."""

    outn: Point  # entrada no inversora de A2
    outp: Point  # entrada no inversora de A1
    out: Point  # salida de A3


def ref_symbol(at: Point, name: str = "ref") -> None:
    """La tensión de referencia como símbolo de masa de señal con su nombre."""
    elm.GroundSignal().theta(0).at(at).label(name, loc="right", fontsize=SMALL_SIZE)


def first_stage(origin: Point) -> tuple[Point, Point, Point, Point]:
    """A2 arriba (outn) y A1 abajo (outp); devuelve las entradas y los nodos o2 y o1."""
    a2 = elm.Opamp(leads=True).right().flip().at(origin).anchor("out")
    a2.label("A2", loc="center", ofst=(-0.5, 0))
    a1 = elm.Opamp(leads=True).right().at(Point((origin.x, origin.y - GAP))).anchor("out")
    a1.label("A1", loc="center", ofst=(-0.5, 0))
    elm.Line().left(0.5).at(a2.in1)
    elm.Line().down(0.7)
    f2 = elm.Dot().label("f2", loc="left", fontsize=SMALL_SIZE)
    elm.Line().left(0.5).at(a1.in1)
    elm.Line().up(0.7)
    f1 = elm.Dot().label("f1", loc="left", fontsize=SMALL_SIZE)
    elm.Resistor().down().at(f2.center).to(f1.center).label("RG\n1 kΩ", loc="top")
    elm.Line().right(0.6).at(a2.out)
    o2 = elm.Dot().label("o2", loc="top", fontsize=SMALL_SIZE)
    elm.Line().right(0.6).at(a1.out)
    o1 = elm.Dot().label("o1", loc="bottom", fontsize=SMALL_SIZE)
    elm.Resistor().right().at(f2.center).tox(o2.center).label("R6  47 kΩ", loc="bottom")
    elm.Line().up().toy(o2.center)
    elm.Resistor().right().at(f1.center).tox(o1.center).label("R5  47 kΩ")
    elm.Line().down().toy(o1.center)
    return a2.in2, a1.in2, o2.center, o1.center


def parallel_cap(start: Point, end: Point, name: str, *, below: bool) -> None:
    """Condensador en paralelo con la resistencia horizontal de `start` a `end`."""
    offset = -1.3 if below else 1.3
    elm.Line().toy(start.y + offset).at(start)
    elm.Capacitor().right().tox(end.x).label(f"{name}  220 nF", loc="bottom" if below else "top")
    elm.Line().toy(end.y)
    elm.Dot().at(start)
    elm.Dot().at(end)


def difference_stage(o2: Point, o1: Point, out_name: str, *, filtered: bool) -> Point:
    """A3: o2 por R7 a nm (inversora) y o1 por R8 a np; devuelve el nodo de salida.

    Con `out_name` vacío no dibuja el terminal de salida (el capítulo sigue dibujando desde ahí).
    """
    mid = (o2.y + o1.y) / 2
    a3 = elm.Opamp(leads=True).right().at(Point((o2.x + 5.4, mid))).anchor("center")
    a3.label("A3", loc="center", ofst=(-0.5, 0))
    elm.Line().left(0.8).at(a3.in1)
    nm = elm.Dot().label("nm", loc="bottom", ofst=(-0.3, 0), fontsize=SMALL_SIZE)
    elm.Line().left(0.8).at(a3.in2)
    np_ = elm.Dot().label("np", loc="top", ofst=(-0.3, 0), fontsize=SMALL_SIZE)
    top = Point((nm.center.x, o2.y))
    elm.Line().up().at(nm.center).toy(o2.y)
    elm.Resistor().left().tox(o2.x).label("R7  10 kΩ")
    elm.Line().down().at(np_.center).toy(o1.y)
    elm.Resistor().left().tox(o1.x).label("R8  10 kΩ", loc="bottom")
    elm.Line().right(0.6).at(a3.out)
    out = elm.Dot()
    if out_name:
        elm.Line().right(0.8)
        elm.Dot(open=True).label(out_name, loc="right")
    feedback_y = o2.y + 1.0
    elm.Line().up().at(out.center).toy(feedback_y)
    elm.Resistor().left().tox(nm.center).label("R9  82 kΩ")
    elm.Line().down().toy(o2.y)
    elm.Dot().at(top)
    if filtered:
        parallel_cap(Point((nm.center.x, feedback_y)), Point((out.center.x, feedback_y)), "C9",
                     below=False)
    bottom = Point((np_.center.x, o1.y))
    elm.Dot().at(bottom)
    elm.Resistor().down().at(bottom).length(2.2).label("R10\n82 kΩ", loc="top")
    end = elm.Line().down(0.01).end
    ref_symbol(end)
    if filtered:
        elm.Line().right(1.2).at(bottom)
        elm.Capacitor().down().length(2.2).label("C10\n220 nF", loc="bottom")
        elm.Line().left(1.2)
    return Point((out.center.x, out.center.y))


def reference(origin: Point, *, filtered: bool) -> None:
    """R11 y R12 desde 5 V (0,495 V en dr) y el seguidor A4, que da ref."""
    elm.Vdd().theta(0).at(origin).label("5 V")
    elm.Resistor().down().at(origin).length(2.0).label("R11\n91 kΩ", loc="top")
    dr = elm.Dot().label("dr", loc="top", ofst=(0.35, 0), fontsize=SMALL_SIZE)
    elm.Resistor().down().length(2.0).label("R12\n10 kΩ", loc="top")
    elm.Ground().theta(0)
    node = dr.center
    if filtered:
        elm.Line().right(1.2).at(dr.center)
        node = elm.Dot().center
        elm.Capacitor().down().length(2.0).label(f"C11\n1 {MICRO}F", loc="bottom")
        elm.Ground().theta(0)
    a4 = elm.Opamp(leads=True).right().flip().at(node + Point((2.4, 0))).anchor("in2")
    a4.label("A4", loc="center", ofst=(-0.5, 0))
    elm.Line().at(node).to(a4.in2)
    elm.Line().right(0.5).at(a4.out)
    out = elm.Dot()
    elm.Line().right(0.6)
    elm.Dot(open=True).label("ref (0,495 V)", loc="right", fontsize=SMALL_SIZE)
    elm.Line().left(0.4).at(a4.in1)
    elm.Line().down(1.0)
    elm.Line().right().tox(out.center)
    elm.Line().up().toy(out.center)


def instrumentation_amp(origin: Point, out_name: str, *, filtered: bool) -> InaPoints:
    """La etapa entera, con la salida de A2 en `origin`."""
    outn, outp, o2, o1 = first_stage(origin)
    out = difference_stage(o2, o1, out_name, filtered=filtered)
    return InaPoints(outn=outn, outp=outp, out=out)
