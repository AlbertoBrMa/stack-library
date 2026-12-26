"""Placa del buck de referencia de *Electrónica de potencia*: 12 V a 5 V y 1 A a 100 kHz.

La etapa de potencia (IRF9540N, SS34, Würth 7447709101, OS-CON de 100 uF, dos cerámicos de 22 uF
y un electrolítico de entrada) y el driver de lado alto del capítulo 8 de ese libro, con los
transistores en SOT-23 y la resistencia de puerta subida a 10 Ω. El PWM llega por J3 desde la placa
del ATmega, que también recibe por J3 las tensiones divididas de la entrada y de la salida.

Dos capas: el lazo caliente (C1, C2, M1 y D1) va entero por la cara de arriba, en zonas de cobre
macizas, y la cara de abajo es un plano de masa sin cortes.
"""

from pathlib import Path

import pcbnew
from kicad.board import Board
from kicad.schematic import Schematic

NAME = "buck"
G = 1.27  # rejilla del esquema
R0805 = "Resistor_SMD:R_0805_2012Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
SOT23 = "Package_TO_SOT_SMD:SOT-23"
TERMINAL = "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
TP = "TestPoint:TestPoint_Pad_D1.5mm"
POWER = {"GND": "power:GND", "+12V": "power:+12V", "+5V": "power:+5V"}

# Referencia, símbolo, valor, huella, posición en la rejilla y conexiones: pin, red, extremo del
# cable que sale del pin (en pasos de rejilla) y si lleva PWR_FLAG.
type Pin = tuple[str, str, int, int]
PARTS: list[tuple[str, str, str, str, tuple[int, int], int, list[Pin]]] = [
    ("J1", "Connector:Screw_Terminal_01x02", "12 V", TERMINAL, (20, 30), 180,
     [("1", "+12V", 4, 0), ("2", "GND", 4, 0)]),
    ("C3", "Device:C_Polarized", "100uF 25V", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm",
     (40, 34), 0, [("1", "+12V", 0, -3), ("2", "GND", 0, 3)]),
    ("C1", "Device:C", "22uF 25V X7R", "Capacitor_SMD:C_1210_3225Metric", (50, 34), 0,
     [("1", "+12V", 0, -3), ("2", "GND", 0, 3)]),
    ("C2", "Device:C", "22uF 25V X7R", "Capacitor_SMD:C_1210_3225Metric", (58, 34), 0,
     [("1", "+12V", 0, -3), ("2", "GND", 0, 3)]),
    ("M1", "Transistor_FET:IRF9540N", "IRF9540N", "Package_TO_SOT_THT:TO-220-3_Vertical",
     (74, 34), 0, [("3", "+12V", 0, -3), ("2", "SW", 0, 3), ("1", "GATE", -3, 0)]),
    ("D1", "Diode:SS34", "SS34", "Diode_SMD:D_SMA", (84, 46), 270,
     [("1", "SW", 0, -3), ("2", "GND", 0, 3)]),
    ("L1", "Device:L", "100uH 7447709101", "Inductor_SMD:L_Wuerth_WE-PD-Typ-LS", (96, 42), 90,
     [("1", "SW", -3, 0), ("2", "+5V", 3, 0)]),
    ("C4", "Device:C_Polarized", "100uF 16V OS-CON", "Capacitor_SMD:CP_Elec_6.3x5.9",
     (110, 46), 0, [("1", "+5V", 0, -3), ("2", "GND", 0, 3)]),
    ("J2", "Connector:Screw_Terminal_01x02", "5 V 1 A", TERMINAL, (128, 46), 0,
     [("1", "+5V", -4, 0), ("2", "GND", -4, 0)]),
    ("TP2", "Connector:TestPoint", "VOUT", TP, (116, 36), 0, [("1", "+5V", 0, 3)]),
    ("TP3", "Connector:TestPoint", "GND", TP, (120, 36), 0, [("1", "GND", 0, 3)]),
    ("TP1", "Connector:TestPoint", "GND", TP, (64, 46), 0, [("1", "GND", 0, 3)]),
    ("R4", "Device:R", "10", R0805, (62, 34), 90, [("1", "GDRV", -3, 0), ("2", "GATE", 3, 0)]),
    ("Q2", "Transistor_BJT:MMBT3904", "MMBT3904", SOT23, (50, 60), 0,
     [("1", "N", -3, 0), ("3", "+12V", 0, -3), ("2", "GDRV", 3, 0)]),
    ("Q3", "Transistor_BJT:MMBT3906", "MMBT3906", SOT23, (50, 78), 0,
     [("1", "N", -3, 0), ("2", "GDRV", 3, 0), ("3", "GND", 0, 3)]),
    ("R2", "Device:R", "1k 1206", "Resistor_SMD:R_1206_3216Metric", (38, 60), 0,
     [("1", "+12V", 0, 3), ("2", "N", 0, 3)]),
    ("Q1", "Transistor_BJT:MMBT3904", "MMBT3904", SOT23, (36, 74), 0,
     [("1", "B1", -3, 0), ("3", "N", 0, -3), ("2", "GND", 0, 3)]),
    ("R1", "Device:R", "1k", R0805, (20, 72), 90, [("1", "PWM", 3, 0), ("2", "B1", 3, 0)]),
    ("C6", "Device:C", "220pF C0G", C0805, (20, 78), 90, [("1", "PWM", 3, 0), ("2", "B1", 3, 0)]),
    ("R3", "Device:R", "10k", R0805, (28, 86), 0, [("1", "B1", 0, 3), ("2", "GND", 0, 3)]),
    ("J3", "Connector_Generic:Conn_01x04", "Control", "Connector_PinHeader_2.54mm:"
     "PinHeader_1x04_P2.54mm_Vertical", (8, 96), 180,
     [("1", "VIN_ADC", 4, 0), ("2", "PWM", 4, 0), ("3", "GND", 4, 0), ("4", "VOUT_ADC", 4, 0)]),
    ("R7", "Device:R", "47k", R0805, (36, 96), 0, [("1", "+12V", 0, 3), ("2", "VIN_ADC", 0, 3)]),
    ("R8", "Device:R", "10k", R0805, (44, 96), 0, [("1", "VIN_ADC", 0, 3), ("2", "GND", 0, 3)]),
    ("C8", "Device:C", "1nF", C0805, (50, 96), 0, [("1", "VIN_ADC", 0, -3), ("2", "GND", 0, 3)]),
    ("R5", "Device:R", "10k", R0805, (64, 96), 0, [("1", "+5V", 0, 3), ("2", "VOUT_ADC", 0, 3)]),
    ("R6", "Device:R", "10k", R0805, (72, 96), 0, [("1", "VOUT_ADC", 0, 3), ("2", "GND", 0, 3)]),
    ("C7", "Device:C", "1nF", C0805, (78, 96), 0, [("1", "VOUT_ADC", 0, -3), ("2", "GND", 0, 3)]),
]
FLAGS = {("J1", "1"), ("J1", "2"), ("J2", "1")}
# Dónde va la referencia de cada huella en la serigrafía (las que no caben en su sitio).
REFS = {
    "J1": (106.0, 101.6), "J2": (148.5, 116.2), "M1": (115.8, 106.9), "C1": (131.0, 111.0),
    "C2": (131.0, 107.6), "D1": (131.0, 114.6), "L1": (127.6, 128.6), "C4": (138.4, 117.3),
    "R1": (106.6, 131.2), "C6": (104.8, 123.7), "R3": (109.4, 124.0), "Q1": (110.4, 126.9),
    "Q3": (114.2, 132.4), "R6": (118.9, 131.9), "R5": (122.5, 131.9), "C7": (124.9, 136.9),
    "R7": (103.2, 129.0), "R8": (100.9, 135.6), "C8": (103.6, 135.6), "R2": (109.6, 119.8),
    "TP1": (112.6, 111.9), "TP2": (143.9, 129.6), "TP3": (138.2, 132.4),
}
BIG_REFS = {"J1", "J2", "M1", "L1"}


def schematic(out: Path) -> None:
    sch = Schematic(NAME, title="Placa del buck de referencia (12 V a 5 V, 1 A)")
    for ref, lib_id, value, footprint, (gx, gy), rotation, pins in PARTS:
        part = sch.symbol(lib_id, ref, value, (gx * G, gy * G), footprint=footprint,
                          rotation=rotation)
        for number, net, dx, dy in pins:
            start = part.pin(number)
            ux, uy = outward(start, (gx * G, gy * G))
            steps = max(abs(dx), abs(dy))
            end = (start[0] + ux * steps * G, start[1] + uy * steps * G)
            if (ref, number) in FLAGS:
                middle = (start[0] + ux * steps * G / 2, start[1] + uy * steps * G / 2)
                sch.wire(start, middle, end)
                sch.power("power:PWR_FLAG", middle, rotation=0 if net != "GND" else 180)
            else:
                sch.wire(start, end)
            if net in POWER:
                flip = (net == "GND" and uy < 0) or (net != "GND" and uy > 0)
                sch.power(POWER[net], end, rotation=180 if flip else 0)
            else:
                sch.label(net, end)
    sch.write(out)


def outward(pin: tuple[float, float], center: tuple[float, float]) -> tuple[int, int]:
    """Dirección en la que el pin sale del símbolo: el cable sigue hacia fuera."""
    dx, dy = pin[0] - center[0], pin[1] - center[1]
    if abs(dx) >= abs(dy):
        return (1 if dx > 0 else -1, 0)
    return (0, 1 if dy > 0 else -1)


def full_zone(pcb: Board, net: str, corners: list[tuple[float, float]], priority: int) -> None:
    """Zona de la cara de arriba unida a sus pads sin alivios térmicos: menos inductancia."""
    zone = pcb.zone(net, "F.Cu", corners, priority=priority)
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)


def place_parts(pcb: Board) -> None:
    for ref, at, rotation in [
        ("J1", (106, 110.5), 90), ("C3", (106, 119), 90),
        ("M1", (118, 117), 90), ("C1", (122.9, 111.0), 0), ("C2", (122.9, 107.6), 0),
        ("D1", (123.6, 114.6), 0), ("L1", (127.6, 123.2), 0), ("C4", (138.4, 123.2), 270),
        ("J2", (148.5, 120.66), 270), ("R4", (118, 121.6), 90),
        ("Q2", (114.2, 125.5), 0), ("Q3", (114.2, 130.0), 0), ("R2", (111.3, 120.0), 270),
        ("Q1", (109.0, 129.0), 0), ("R1", (104.8, 127.3), 0), ("C6", (104.8, 125.0), 0),
        ("R3", (107.5, 125.2), 90), ("J3", (110, 136), 90),
        ("R7", (101.6, 127.5), 270), ("R8", (101.6, 131.3), 270), ("C8", (103.6, 131.3), 270),
        ("R5", (122.5, 133.2), 180), ("R6", (118.9, 133.2), 180), ("C7", (122.5, 135.6), 180),
        ("TP1", (112.6, 114.4), 0), ("TP2", (141.6, 129.6), 0), ("TP3", (138.2, 130.2), 0),
    ]:
        pcb.place(ref, at, rotation=rotation)
    for ref, (x, y) in REFS.items():
        field = pcb.footprint(ref).Reference()
        field.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
        field.SetTextAngleDegrees(0)
        if ref not in BIG_REFS:
            field.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8), pcbnew.FromMM(0.8)))
            field.SetTextThickness(pcbnew.FromMM(0.12))
    for ref in ("TP1", "TP2", "TP3"):
        pcb.footprint(ref).SetExcludedFromBOM(False)  # como en el símbolo


def power_copper(pcb: Board) -> None:
    full_zone(pcb, "+12V", [(101.5, 105.9), (123.1, 105.9), (123.1, 112.9), (116.6, 112.9),
                            (116.6, 124.0), (113.8, 124.0), (113.8, 122.4), (101.5, 122.4)], 1)
    full_zone(pcb, "/SW", [(116.9, 113.3), (123.0, 113.3), (123.0, 116.8), (124.3, 119.8),
                           (124.3, 126.1), (121.0, 126.1), (121.0, 117.5), (119.9, 116.0),
                           (116.9, 116.0)], 2)
    full_zone(pcb, "GND", [(123.5, 105.8), (129.5, 105.8), (129.5, 116.6), (124.1, 116.6),
                           (124.1, 113.2), (123.5, 113.2)], 2)
    full_zone(pcb, "+5V", [(130.8, 117.6), (151.5, 117.6), (151.5, 123.2), (136.0, 123.2),
                           (134.4, 126.2), (130.8, 126.2)], 1)
    for at in [(127.6, 107.0), (127.6, 109.0), (127.6, 111.0), (127.6, 113.0), (128.4, 115.5),
               (126.4, 115.9)]:
        pcb.via(at, net="GND")
    pcb.zone("GND", "B.Cu")


def driver_tracks(pcb: Board) -> None:
    pcb.connect(("M1", "1"), ("R4", "2"))
    pcb.track([pcb.pad("Q2", "2"), (116.8, 126.45), (118.0, 125.25), pcb.pad("R4", "1")],
              net="/GDRV")
    pcb.track([pcb.pad("Q3", "2"), (116.8, 130.95), (116.8, 126.45)], net="/GDRV")
    pcb.track([(115.14, 123.6), pcb.pad("Q2", "3")], net="+12V", width=0.6)
    pcb.track([pcb.pad("R2", "2"), (111.3, 124.55), pcb.pad("Q2", "1")], net="/N")
    pcb.track([(111.3, 124.55), (111.3, 129.05), pcb.pad("Q3", "1")], net="/N")
    pcb.track([pcb.pad("Q1", "3"), (111.3, 129.0)], net="/N")
    pcb.track([pcb.pad("C6", "2"), pcb.pad("R1", "2")], net="/B1")
    pcb.track([pcb.pad("R1", "2"), (107.0, 128.05), pcb.pad("Q1", "1")], net="/B1")
    pcb.track([pcb.pad("R3", "1"), (107.5, 127.0), (107.0, 128.05)], net="/B1")
    pcb.track([pcb.pad("C6", "1"), pcb.pad("R1", "1"), (104.6, 128.4), (105.5, 129.3),
               (105.5, 133.0), (112.54, 133.0), pcb.pad("J3", "2")], net="/PWM")
    gnd_via(pcb, ("Q3", "3"), (115.4, 128.8))
    gnd_via(pcb, ("Q1", "2"), (108.06, 131.3))
    gnd_via(pcb, ("R3", "2"), (107.5, 123.0))
    gnd_via(pcb, ("C3", "2"), (104.0, 116.5))
    gnd_via(pcb, ("TP1", "1"), (112.6, 116.3))


def gnd_via(pcb: Board, pad: tuple[str, str], at: tuple[float, float]) -> None:
    pcb.track([pcb.pad(*pad), at], net="GND")
    pcb.via(at, net="GND")


def sense_tracks(pcb: Board) -> None:
    """Las medidas salen de los puntos que importan (C4 para la salida) por pistas finas."""
    pcb.track([pcb.pad("C4", "1"), (141.6, 120.4), (141.6, 132.4), (124.6, 132.4),
               pcb.pad("R5", "1")], net="+5V", width=0.3)
    pcb.track([pcb.pad("C7", "1"), (122.5, 134.3), pcb.pad("R5", "2"), pcb.pad("R6", "1"),
               (120.2, 134.0), (120.2, 137.9), (117.62, 137.9), pcb.pad("J3", "4")],
              net="/VOUT_ADC", width=0.3)
    gnd_via(pcb, ("R6", "2"), (116.6, 133.2))
    gnd_via(pcb, ("C7", "2"), (121.55, 137.6))
    pcb.track([(101.6, 122.0), pcb.pad("R7", "1")], net="+12V", width=0.3)
    pcb.track([pcb.pad("R7", "2"), pcb.pad("R8", "1"), pcb.pad("C8", "1"), (104.75, 130.05),
               (104.75, 136.0), pcb.pad("J3", "1")], net="/VIN_ADC", width=0.3)
    gnd_via(pcb, ("R8", "2"), (102.6, 134.0))
    pcb.track([pcb.pad("C8", "2"), (102.6, 134.0)], net="GND")
    gnd_via(pcb, ("C4", "2"), (138.4, 128.2))
    gnd_via(pcb, ("TP3", "1"), (136.4, 130.2))


def board(out: Path) -> None:
    pcb = Board(out, NAME)
    pcb.outline_rect(100, 100, 55, 40)
    place_parts(pcb)
    power_copper(pcb)
    driver_tracks(pcb)
    sense_tracks(pcb)
    pcb.text("12 V", (109, 102))
    pcb.text("5 V", (148.5, 131.0))
    pcb.text("VIN PWM GND VOUT", (113.8, 139.0), size=0.8)
    pcb.save()


def build(out: Path) -> None:
    schematic(out)
    board(out)
