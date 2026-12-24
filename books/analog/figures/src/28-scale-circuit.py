"""Capítulo 28: el circuito completo de la báscula (célula, ajuste de cero, etapa y ADC)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import analog_b_ina, schem
from schemdraw.util import Point

SMALL = 12
MICRO = "\N{MICRO SIGN}"

# schemdraw coloca las patillas del lado derecho de abajo arriba.
CELL_PINS = [
    elm.IcPin(name="verde", side="right", anchorname="outp"),
    elm.IcPin(name="blanco", side="right", anchorname="outn"),
    elm.IcPin(name="rojo (excit+)", side="top", anchorname="red"),
    elm.IcPin(name="negro (0)", side="bottom", anchorname="black"),
]


def net(at: Point, name: str, direction: str) -> None:
    """Un hilo corto que acaba en un terminal con el nombre del nodo."""
    line = elm.Line().at(at)
    getattr(line, direction)(0.8)
    elm.Dot(open=True).label(name, loc=direction, fontsize=SMALL)


def output_filter(out: Point) -> None:
    """o3 por R13 al pin ADC0, con C13 a masa."""
    elm.Line().right(0.8).at(out)
    o3 = elm.Dot().label("o3", loc="top", fontsize=SMALL)
    elm.Resistor().down().length(2.4).at(o3.center).label("R13\n10 kΩ", loc="bottom")
    adc = elm.Dot()
    elm.Capacitor().down().length(2.0).label(f"C13\n1 {MICRO}F", loc="bottom")
    elm.Ground().theta(0)
    elm.Line().right(0.8).at(adc.center)
    elm.Dot(open=True).label("adc\n(ADC0)", loc="right", fontsize=SMALL)


def cell_and_zero(origin: Point) -> None:
    """La célula de 1 kg alimentada desde AVCC y el trimmer que inyecta por Rz en outp."""
    cell = elm.Ic(pins=CELL_PINS, pinspacing=1.4, edgepadH=0.9, size=(3.6, 3.6), plblsize=SMALL)
    cell.at(origin).anchor("outn").label("célula\n1 kg", loc="center", ofst=(-0.5, 0))
    elm.Line().up(0.6).at(cell.red)
    elm.Vdd().theta(0).label("5 V (AVCC)")
    elm.Line().down(0.4).at(cell.black)
    elm.Ground().theta(0)
    net(cell.outn, "outn", "right")
    elm.Line().right(1.4).at(cell.outp)
    outp = elm.Dot()
    elm.Line().right(0.8)
    elm.Dot(open=True).label("outp", loc="right", fontsize=SMALL)
    rz = elm.Resistor().down().length(2.2).at(outp.center).label("Rz\n100 kΩ", loc="top")
    trimmer = elm.Potentiometer().down().flip().at(rz.end + Point((2.2, 0))).anchor("tap")
    trimmer.label("trimmer\n10 kΩ", loc="bottom", fontsize=SMALL)
    elm.Line().right().at(rz.end).to(trimmer.tap)
    elm.Label().at(rz.end + Point((0.7, 0.3))).label("w", fontsize=SMALL)
    elm.Vdd().theta(0).at(trimmer.start).label("5 V")
    elm.Ground().theta(0).at(trimmer.end)


def draw() -> str:
    with schem.drawing() as d:
        ina = analog_b_ina.instrumentation_amp(Point((0, 0)), "", filtered=True)
        net(ina.outn, "outn", "left")
        net(ina.outp, "outp", "left")
        output_filter(ina.out)
        cell_and_zero(Point((-1.6, -10.4)))
        analog_b_ina.reference(Point((-0.4, -16.4)), filtered=True)
    return schem.to_svg(d)
