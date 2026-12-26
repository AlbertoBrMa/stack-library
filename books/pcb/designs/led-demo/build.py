"""Diseño de ejemplo: un LED con su resistencia, alimentado por un conector de dos pines.

Placa de 30 por 20 mm y dos capas: las pistas de +5 V y del ánodo van por la cara superior y la
masa es un plano que ocupa toda la cara inferior.
"""

from pathlib import Path

from kicad.board import Board
from kicad.schematic import Schematic

NAME = "led-demo"
G = 1.27  # rejilla del esquema
RESISTOR = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
LED = "LED_THT:LED_D5.0mm"
HEADER = "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical"


def schematic(out: Path) -> None:
    sch = Schematic(NAME, title="LED de demostración")
    r1 = sch.symbol("Device:R", "R1", "470", (40 * G, 36 * G), footprint=RESISTOR)
    d1 = sch.symbol("Device:LED", "D1", "rojo", (40 * G, 45 * G), rotation=90, footprint=LED)
    j1 = sch.symbol("Connector_Generic:Conn_01x02", "J1", "5 V", (60 * G, 42 * G),
                    footprint=HEADER)
    sch.wire(sch.power("power:+5V", (40 * G, 30 * G)), r1.pin("1"))
    sch.wire(r1.pin("2"), d1.pin("A"))
    sch.label("LED_A", r1.pin("2"))
    sch.wire(d1.pin("K"), sch.power("power:GND", (40 * G, 50 * G)))
    # J1 trae la alimentación: PWR_FLAG le dice al ERC que esas dos redes tienen quien las alimente.
    flag_5v, flag_gnd = (53 * G, 42 * G), (53 * G, 44 * G)
    sch.wire(j1.pin("1"), flag_5v, (50 * G, 42 * G), sch.power("power:+5V", (50 * G, 37 * G)))
    sch.wire(j1.pin("2"), flag_gnd, (50 * G, 44 * G), sch.power("power:GND", (50 * G, 50 * G)))
    sch.power("power:PWR_FLAG", flag_5v)
    sch.power("power:PWR_FLAG", flag_gnd, rotation=180)
    sch.write(out)


def board(out: Path) -> None:
    pcb = Board(out, NAME)
    pcb.outline_rect(100, 100, 30, 20)
    pcb.place("J1", (104, 108.73))
    pcb.place("R1", (109, 108.73))
    pcb.place("D1", (124, 108.73), rotation=180)
    pcb.connect(("J1", "1"), ("R1", "1"))
    pcb.connect(("R1", "2"), ("D1", "2"))
    pcb.zone("GND", "B.Cu")
    pcb.text("LED demo", (115, 116))
    pcb.save()


def build(out: Path) -> None:
    schematic(out)
    board(out)
