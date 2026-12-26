"""Proyecto del capítulo 6: la fuente regulada de 5 V y 1 A con el LM2940, en una placa THT.

Es la fuente del capítulo 6 de *Electrónica de potencia*: un LM2940CT-5.0 en TO-220 con
470 nF en la entrada y un electrolítico de 47 microfaradios en la salida, más un piloto (R1 y
D1), tres puntos de prueba y cuatro taladros de M3. Placa de 60 por 40 mm y dos capas: la
entrada y la salida van por pistas de 1,5 mm en la cara superior y la masa es un plano en cada
cara. El regulador está en el borde de arriba, con la lengüeta hacia fuera, para atornillarle un
disipador que sobresalga de la placa.

La biblioteca de KiCad 10 no tiene el LM2940: se usa el símbolo del 7805 en TO-220, que tiene
las mismas patillas (1 entrada, 2 masa, 3 salida; capítulo 4).
"""

from pathlib import Path

from kicad.board import Board
from kicad.schematic import Schematic

NAME = "regulated-supply"
G = 1.27  # rejilla del esquema

TERMINAL = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
TO220 = "Package_TO_SOT_THT:TO-220-3_Vertical"
C_DISC = "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm"
C_ELEC = "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm"
RESISTOR = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
LED = "LED_THT:LED_D3.0mm"
TEST_POINT = "TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm"
HOLE = "MountingHole:MountingHole_3.2mm_M3"

POWER = 1.5  # mm, ancho de las pistas de entrada y salida (1 A; capítulo 7)


def p(x: float, y: float) -> tuple[float, float]:
    """Punto del esquema en pasos de rejilla, con la hoja centrada en el A4."""
    return ((x + 40) * G, (y + 30) * G)


def schematic(out: Path) -> None:
    sch = Schematic(NAME, title="Fuente regulada de 5 V y 1 A (LM2940)")
    top, gnd = 10, 30  # altura de la línea de alimentación y de la de masa, en pasos
    j1 = sch.symbol("Connector:Screw_Terminal_01x02", "J1", "9 V (6 a 26 V)", p(0, 20),
                    rotation=180, footprint=TERMINAL)
    c1 = sch.symbol("Device:C", "C1", "0,47 \u00b5F 50 V X7R", p(24, 20), footprint=C_DISC)
    u1 = sch.symbol("Regulator_Linear:LM7805_TO220", "U1", "LM2940CT-5.0", p(36, top),
                    footprint=TO220)
    c2 = sch.symbol("Device:C_Polarized", "C2", "47 \u00b5F 35 V", p(52, 20), footprint=C_ELEC)
    r1 = sch.symbol("Device:R", "R1", "1 kΩ 1/4 W", p(64, 16), footprint=RESISTOR)
    d1 = sch.symbol("Device:LED", "D1", "verde", p(64, 24), rotation=90, footprint=LED)
    j2 = sch.symbol("Connector:Screw_Terminal_01x02", "J2", "5 V 1 A", p(84, 20),
                    footprint=TERMINAL)

    # Entrada: J1 → VIN → C1 y la patilla IN de U1. J1 trae la alimentación: PWR_FLAG.
    vin_in, gnd_in = j1.pin("2"), j1.pin("1")
    sch.wire(vin_in, (p(8, 0)[0], vin_in[1]), p(8, top), p(12, top), p(16, top), p(24, top),
             u1.pin("1"))
    sch.wire(p(24, top), c1.pin("1"))
    sch.power("power:PWR_FLAG", p(8, top))
    sch.label("VIN", p(12, top))
    sch.symbol("Connector:TestPoint", "TP1", "VIN", p(16, top), footprint=TEST_POINT)
    for x in (8, 16, 24):
        sch.junction(p(x, top))

    # Salida: patilla OUT → +5V → C2, el piloto, TP2 y J2.
    sch.wire(u1.pin("3"), p(52, top), p(58, top), p(64, top), p(74, top), p(78, top),
             (p(78, 0)[0], j2.pin("1")[1]), j2.pin("1"))
    sch.wire(p(52, top), c2.pin("1"))
    sch.wire(p(64, top), r1.pin("1"))
    sch.wire(r1.pin("2"), d1.pin("A"))
    sch.power("power:+5V", p(58, top))
    sch.symbol("Connector:TestPoint", "TP2", "+5V", p(74, top), footprint=TEST_POINT)
    for x in (52, 58, 64, 74):
        sch.junction(p(x, top))

    # Masa: una sola línea abajo que une todo.
    sch.wire(gnd_in, (p(8, 0)[0], gnd_in[1]), p(8, gnd), p(16, gnd), p(24, gnd), p(36, gnd),
             p(52, gnd), p(64, gnd), p(78, gnd), (p(78, 0)[0], j2.pin("2")[1]), j2.pin("2"))
    sch.wire(c1.pin("2"), p(24, gnd))
    sch.wire(u1.pin("2"), p(36, gnd))
    sch.wire(c2.pin("2"), p(52, gnd))
    sch.wire(d1.pin("K"), p(64, gnd))
    sch.power("power:PWR_FLAG", p(8, gnd), rotation=180)
    sch.symbol("Connector:TestPoint", "TP3", "GND", p(16, gnd), footprint=TEST_POINT)
    sch.power("power:GND", p(36, gnd))
    for x in (8, 16, 24, 36, 52, 64):
        sch.junction(p(x, gnd))

    for n in range(1, 5):
        sch.symbol("Mechanical:MountingHole", f"H{n}", "M3", p(6 * n - 6, 46), footprint=HOLE)
    sch.text("U1: símbolo del 7805 en TO-220, con las mismas patillas que el LM2940 "
             "(1 IN, 2 GND, 3 OUT).\nCon 9 V y 1 A disipa 4,3 W: disipador de 10 °C/W o menos.",
             p(42, -4))
    sch.text("C2: electrolítico con ESR entre 0,1 y 1 Ω. No poner un cerámico: oscila.\n"
             "C1 y C2 pegados a U1, con su masa corta hasta la patilla 2.", p(42, 38))
    sch.text("H1 a H4: taladros de M3 sin cobre en las esquinas.", p(42, 46))
    sch.write(out)


def board(out: Path) -> None:
    pcb = Board(out, NAME)
    pcb.outline_rect(100, 100, 60, 40)
    # Taladros de M3 a 4 mm de cada esquina; su referencia no hace falta en la serigrafía.
    for n, at in enumerate(((104, 104), (156, 104), (104, 136), (156, 136)), start=1):
        pcb.place(f"H{n}", at).Reference().SetVisible(False)
    # U1 en el borde de arriba con la lengüeta hacia fuera: el disipador sobresale de la placa.
    pcb.place("U1", (127.46, 106))
    pcb.place("C1", (124, 110), rotation=270)   # pad 1 (VIN) arriba, a 4 mm de IN
    pcb.place("C2", (136.5, 111.5))             # pad 1 (+) a 6 mm de OUT
    # Las bornas, con la entrada del cable hacia el borde.
    pcb.place("J1", (106, 115), rotation=270)   # pad 1 masa, pad 2 VIN
    pcb.place("J2", (154, 120), rotation=90)    # pad 1 +5V, pad 2 masa
    pcb.place("TP1", (114, 120.08))
    pcb.place("TP2", (146, 120))
    pcb.place("TP3", (124, 130))
    pcb.place("R1", (138, 128))
    pcb.place("D1", (145.62, 134))
    # Entrada: J1 → TP1 → C1 → IN de U1, por la cara de arriba.
    pcb.connect(("J1", "2"), ("TP1", "1"), width=POWER)
    pcb.connect(("TP1", "1"), ("C1", "1"), through=[(118, 120.08), (118, 110)], width=POWER)
    pcb.connect(("C1", "1"), ("U1", "1"), through=[(124, 106)], width=POWER)
    # Salida: OUT de U1 → C2 → TP2 → J2, y el piloto colgado de ella.
    pcb.connect(("U1", "3"), ("C2", "1"), through=[(136.5, 106)], width=POWER)
    pcb.connect(("C2", "1"), ("TP2", "1"), through=[(136.5, 120)], width=POWER)
    pcb.connect(("TP2", "1"), ("J2", "1"), width=POWER)
    pcb.track([(138, 120), pcb.pad("R1", "1")], net="+5V", width=0.5)
    pcb.connect(("R1", "2"), ("D1", "2"), through=[(148.16, 134)], width=0.5)
    # Masa: un plano en cada cara (todos los pads de masa son pasantes y tocan los dos).
    pcb.zone("GND", "F.Cu", clearance=0.5)
    pcb.zone("GND", "B.Cu", clearance=0.5)
    pcb.text("IN 6-26 V", (106, 124.5), size=1.2)
    pcb.text("+", (110, 120.08), size=1.5)
    pcb.text("-", (110, 115), size=1.5)
    pcb.text("OUT 5 V 1 A", (153, 125), size=1.2)
    pcb.text("+", (150.5, 120), size=1.5)
    pcb.text("-", (150.5, 114.92), size=1.5)
    pcb.text("Fuente 5 V - LM2940", (130, 138), size=1.2)
    pcb.save()


def build(out: Path) -> None:
    schematic(out)
    board(out)
