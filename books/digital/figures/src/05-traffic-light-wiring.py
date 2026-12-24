"""Capítulo 5: el semáforo en la placa (cinco LED con 330 Ω y un pulsador a masa en PD2)."""

# schemdraw no tipa los constructores de sus elementos.
# mypy: disable-error-code="no-untyped-call"

import schemdraw.elements as elm
from figures import schem
from schemdraw.util import Point

SMALL = 12

# De arriba abajo: patilla, nombre en la placa Arduino y lo que enciende.
LEDS = [
    ("PB0", "D8", "verde coches"),
    ("PB1", "D9", "ámbar coches"),
    ("PB2", "D10", "rojo coches"),
    ("PB3", "D11", "verde peatones"),
    ("PB4", "D12", "rojo peatones"),
]


def led_row(start: Point, name: str) -> None:
    elm.Line().right(0.6).at(start)
    elm.Resistor().right().length(2.2).label("330 Ω", fontsize=SMALL)
    elm.LED().right().length(1.8)
    elm.Line().right(0.4)
    ground = elm.Ground().theta(0)
    elm.Label().at(ground.start + Point((0.5, 0))).label(name, loc="right", fontsize=SMALL)


def draw() -> str:
    pins = [elm.IcPin(name="PD2 (D2)", side="right", anchorname="PD2")]
    pins += [
        elm.IcPin(name=f"{pin} ({board})", side="right", anchorname=pin)
        for pin, board, _ in reversed(LEDS)
    ]
    with schem.drawing() as d:
        mcu = elm.Ic(pins=pins, pinspacing=1.2, edgepadH=0.6, size=(3.4, 7.8), plblsize=SMALL)
        mcu.label("ATmega328P", loc="top")
        for pin, _, name in LEDS:
            led_row(getattr(mcu, pin), name)
        elm.Line().right(0.6).at(mcu.PD2)
        elm.Button().right().length(2.2).label("pulsador", loc="bottom", fontsize=SMALL)
        elm.Line().right(2.2)
        ground = elm.Ground().theta(0)
        note = "pull-up interno en PD2"
        elm.Label().at(ground.start + Point((0.5, 0))).label(note, loc="right", fontsize=SMALL)
    return schem.to_svg(d)
