"""Capítulo 22: la fuente del proyecto: el buck, el ATmega328P y sus tres medidas."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

TOP = 7.0
SMALL = 12
MU = "\N{MICRO SIGN}"
Y_IC = -1.0

MCU_PINS = [
    elm.IcPin(name="PB1 OC1A", side="top", anchorname="PB1"),
    elm.IcPin(name="PC2 ADC2", side="top", anchorname="ADC2"),
    elm.IcPin(name="PD7 AIN1", side="top", anchorname="AIN1"),
    elm.IcPin(name="PC0 ADC0", side="top", anchorname="ADC0"),
    elm.IcPin(name="PD6 AIN0", side="top", anchorname="AIN0"),
]


DRIVER_PINS = [
    elm.IcPin(name="", side="bottom", anchorname="G"),
    elm.IcPin(name="", side="left", anchorname="IN"),
]


def route(start: Point, pin: Point, y_jog: float) -> None:
    """Del nudo baja hasta y_jog, va en horizontal hasta la patilla y baja a ella."""
    elm.Line().down().at(start).toy(y_jog)
    elm.Line().right().tox(pin.x) if pin.x >= start.x else elm.Line().left().tox(pin.x)
    elm.Line().down().toy(pin.y)


def divider(x: float, top: float, upper: str, lower: str) -> Point:
    """Divisor vertical desde (x, top) hasta masa; devuelve el punto medio."""
    elm.Resistor().down().at((x, top)).length(1.6).label(upper, loc="bottom")
    tap = elm.Dot()
    elm.Resistor().down().length(1.6).label(lower, loc="bottom")
    elm.Ground().theta(0)
    center: Point = tap.center
    return center


def small_cap(start: Point, right: float) -> Point:
    """Condensador de 1 nF a masa, a la derecha de un nudo; devuelve su nudo de arriba."""
    elm.Line().right(right).at(start)
    top = elm.Dot()
    elm.Capacitor().down().length(1.2).label("1 nF", loc="bottom", fontsize=SMALL)
    elm.Ground().theta(0)
    center: Point = top.center
    return center


def input_stage() -> Point:
    """Fuente de 12 V, Cin y el divisor de Vin; devuelve la toma del divisor."""
    elm.SourceV().up().at((0, 3.6)).toy(TOP)
    elm.Label().at((-0.9, 5.3)).label("12 V")
    elm.Ground().theta(0).at((0, 3.6))
    elm.Line().right().at((0, TOP)).tox(4.8)
    elm.Dot().at((1.3, TOP))
    elm.Capacitor().down().at((1.3, TOP)).length(2.0).label(f"Cin\n22 {MU}F", loc="bottom")
    elm.Ground().theta(0)
    elm.Dot().at((2.7, TOP))
    tap = divider(2.7, TOP, "47 kΩ", "10 kΩ")
    end: Point = elm.Line().left(0.7).at(tap).end
    return end


def power_stage() -> tuple[elm.Element, Point]:
    """MOSFET con su driver, diodo, bobina y Cout; devuelve el driver y el nudo out."""
    q = elm.PFet().theta(90).anchor("source").at((4.8, TOP))
    elm.Label().at((q.center[0], TOP - 0.6)).label("M1 IRF9540N", fontsize=SMALL)
    elm.Line().up(0.5).at(q.gate)
    drv = elm.Ic(size=(2.0, 1.2), pins=DRIVER_PINS, pinspacing=1.0).theta(0).anchor("G")
    drv.label("driver\n(cap. 8)", loc="center", fontsize=SMALL)
    elm.Line().right(1.2).at(q.drain)
    sw = elm.Dot().label("sw", loc="top")
    diode = elm.Schottky().up().at((sw.center[0], 3.6)).toy(sw.center[1])
    diode.label("D1\nSS34", loc="bottom")
    elm.Ground().theta(0).at((sw.center[0], 3.6))
    elm.Inductor().right().at(sw.center).label(f"L1  100 {MU}H", loc="top")
    out = elm.Dot().label("out", loc="top")
    elm.Capacitor().down().length(2.0).label(f"Cout\n100 {MU}F", loc="top")
    elm.Ground().theta(0)
    center: Point = out.center
    return drv, center


def measures(out: Point) -> tuple[Point, Point, Point]:
    """Carga, shunt con su filtro, divisor de Vout y umbral; devuelve AIN1, ADC0 y AIN0."""
    elm.Line().right(2.4).at(out)
    load_top = elm.Dot()
    elm.Resistor().down().length(1.8).label("carga\n10 Ω", loc="top")
    s = elm.Dot().label("s", loc="left")
    elm.Resistor().down().length(1.4).label("Rs\n0,1 Ω", loc="bottom")
    elm.Ground().theta(0)
    elm.Resistor().right().at(s.center).length(1.6).label("1 kΩ", loc="top", fontsize=SMALL)
    ain1 = elm.Dot().center
    small_cap(ain1, 0.01)
    x_div = load_top.center[0] + 3.4
    elm.Line().right().at(load_top.center).tox(x_div)
    adc0 = divider(x_div, TOP, "10 kΩ", "10 kΩ")
    c_top = small_cap(adc0, 2.0)
    x_thr = c_top[0] + 1.6
    elm.Vdd().theta(0).at((x_thr, TOP)).label("+5 V")
    thr = divider(x_thr, TOP, "47 kΩ", "2 kΩ")
    return ain1, adc0, thr


def draw() -> str:
    with schem.drawing() as d:
        vin_tap = input_stage()
        drv, out = power_stage()
        ain1, adc0, thr = measures(out)
        mcu = elm.Ic(pins=MCU_PINS, pinspacing=2.6, edgepadW=0.8, size=(14.0, 1.6))
        mcu.theta(0).at((1.0, Y_IC - 1.6))
        mcu.label("ATmega328P (5 V de un regulador lineal; AVCC = referencia)", loc="bottom")
        # PB1 da la vuelta por la izquierda hasta el driver; las demás bajan sin cruzarse.
        elm.Line().left().at(drv.IN).tox(-1.8)
        route(elm.Line().down(0.01).end, mcu.PB1, 0.6)
        route(vin_tap, mcu.ADC2, 1.2)
        route(ain1, mcu.AIN1, 2.4)
        route(adc0, mcu.ADC0, 2.0)
        route(thr, mcu.AIN0, 1.6)
    return schem.to_svg(d)
