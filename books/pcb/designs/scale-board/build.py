"""Capítulo 26: la etapa de la báscula de *Electrónica analógica* (capítulos 26 a 28) en una placa
de dos capas de 60 por 40 mm, unida a la placa con ATmega328P del capítulo 16 por J1 (AVCC, GND,
ADC, GND), con puntos de prueba, un shunt de calibración (JP1) y serigrafía útil (capítulo 25).
Las referencias son las de *Electrónica analógica* (R5 a R13, C9 a C13), salvo Rz (R3) y RG (R4).
"""

from pathlib import Path

from kicad import sexpr
from kicad.board import Board, Point
from kicad.rules import Rules
from kicad.schematic import Schematic

NAME = "scale-board"
G = 1.27  # rejilla del esquema
R0805 = "Resistor_SMD:R_0805_2012Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
TRIMMER = "Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical"
HEADER4 = "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical"
HEADER2 = "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical"
TP_PAD = "TestPoint:TestPoint_Pad_D1.5mm"
TP_LOOP = "TestPoint:TestPoint_Loop_D2.50mm_Drill1.0mm"
OPAMP = "Amplifier_Operational:MCP6002-xSN"
HOLE = "MountingHole:MountingHole_3.2mm_M3"

# Pasivos: valor, posición en el esquema (pasos de rejilla) y redes de sus pines 1 y 2.
PASSIVES = {
    "R3": ("100k", (64, 40), "W", "OUTP"), "R4": ("1k", (100, 50), "F1", "F2"),
    "R5": ("47k", (90, 40), "O1", "F1"), "R6": ("47k", (110, 40), "O2", "F2"),
    "R7": ("10k", (140, 40), "O2", "NM"), "R8": ("10k", (130, 40), "O1", "NP"),
    "R9": ("82k", (160, 40), "NM", "O3"), "R10": ("82k", (150, 40), "NP", "REF"),
    "R11": ("91k", (170, 75), "AVCC", "DR"), "R12": ("10k", (180, 75), "DR", "GND"),
    "R13": ("10k", (200, 40), "O3", "ADC"), "R14": ("1M", (64, 75), "CAL", "GND"),
    "C9": ("220n", (160, 52), "NM", "O3"), "C10": ("220n", (150, 52), "NP", "REF"),
    "C11": ("1u", (190, 75), "DR", "GND"), "C13": ("1u", (210, 40), "ADC", "GND"),
    "C1": ("100n", (120, 75), "AVCC", "GND"), "C2": ("100n", (130, 75), "AVCC", "GND"),
    "C3": ("10u", (140, 75), "AVCC", "GND"),
}
# El resto: símbolo, valor, posición en el esquema, huella y redes de los pines 1, 2…
CONN = "Connector_Generic:Conn_01x04"
PARTS = {
    "RV1": ("Device:R_Potentiometer_Trim", "10k", (50, 40), TRIMMER, ("AVCC", "W", "GND")),
    "JP1": ("Jumper:Jumper_2_Open", "CAL", (50, 75), HEADER2, ("OUTN", "CAL")),
    "J2": (CONN, "célula", (25, 60), HEADER4, ("AVCC", "OUTN", "OUTP", "GND")),
    "J1": (CONN, "ATmega", (222, 60), HEADER4, ("AVCC", "GND", "ADC", "GND")),
}
# Puntos de prueba: referencia, nudo y posición en el esquema.
TEST_POINTS = {
    "TP1": "AVCC", "TP2": "OUTP", "TP3": "OUTN", "TP4": "O1", "TP5": "O2",
    "TP6": "REF", "TP7": "O3", "TP8": "ADC", "TP9": "GND",
}
# Unidades de los operacionales: (referencia, unidad, posición, redes de +, - y salida).
OPAMPS = (
    ("U1", 2, (80, 60), ("OUTP", "F1", "O1")),     # A1
    ("U1", 1, (80, 75), ("OUTN", "F2", "O2")),     # A2
    ("U2", 1, (170, 60), ("NP", "NM", "O3")),      # A3, el diferencial
    ("U2", 2, (200, 60), ("DR", "REF", "REF")),    # A4, el seguidor de la referencia
)


def grid(point: tuple[int, int]) -> Point:
    return (point[0] * G, point[1] * G)


def attach(sch: Schematic, net: str, point: Point) -> None:
    """Une el extremo de un pin a su red: símbolo de masa o etiqueta."""
    if net == "GND":
        sch.power("power:GND", point)
    else:
        sch.label(net, point)


def schematic(out: Path) -> None:
    sch = Schematic(NAME, title="Báscula: etapa analógica")
    for ref, (value, where, net1, net2) in PASSIVES.items():
        footprint = R0805 if ref[0] == "R" else C1206 if ref in {"C3", "C9", "C10"} else C0805
        part = sch.symbol(f"Device:{ref[0]}", ref, value, grid(where), footprint=footprint)
        attach(sch, net1, part.pin("1"))
        attach(sch, net2, part.pin("2"))
    for ref, unit, where, (plus, minus, output) in OPAMPS:
        amp = sch.symbol(OPAMP, ref, "MCP6002", grid(where), footprint=SOIC8, unit=unit)
        pins = ("3", "2", "1") if unit == 1 else ("5", "6", "7")
        for number, net in zip(pins, (plus, minus, output), strict=True):
            attach(sch, net, amp.pin(number))
    for ref, x in (("U1", 100), ("U2", 190)):
        power = sch.symbol(OPAMP, ref, "MCP6002", grid((x, 90)), footprint=SOIC8, unit=3)
        attach(sch, "AVCC", power.pin("8"))
        attach(sch, "GND", power.pin("4"))
    for ref, (lib_id, value, where, footprint, nets) in PARTS.items():
        part = sch.symbol(lib_id, ref, value, grid(where), footprint=footprint)
        for pin, net in enumerate(nets, 1):
            attach(sch, net, part.pin(str(pin)))
    for index, (ref, net) in enumerate(TEST_POINTS.items()):
        footprint = TP_LOOP if net == "GND" else TP_PAD
        tp = sch.symbol("Connector:TestPoint", ref, net, grid((60 + 14 * index, 110)),
                        footprint=footprint)
        node = sch.items[-1]
        if footprint == TP_PAD and isinstance(node, list):
            exclude_from_bom(node)
        attach(sch, net, tp.pin("1"))
    for ref, x in (("H1", 30), ("H2", 40)):
        sch.symbol("Mechanical:MountingHole", ref, "M3", grid((x, 125)), footprint=HOLE)
    connectors(sch)
    sch.write(out)


def exclude_from_bom(node: list[sexpr.Node]) -> None:
    """Un punto de prueba que es solo un pad no se compra (lo dice su huella y la paridad)."""
    for child in node:
        if isinstance(child, list) and child[:1] == ["in_bom"]:
            child[1] = "no"


def connectors(sch: Schematic) -> None:
    """J1 trae la alimentación de la placa del ATmega: PWR_FLAG en AVCC y en GND."""
    flag_avcc, flag_gnd = grid((205, 100)), grid((215, 100))
    sch.power("power:PWR_FLAG", flag_avcc)
    sch.label("AVCC", flag_avcc)
    sch.power("power:PWR_FLAG", flag_gnd)
    sch.power("power:GND", flag_gnd)


BUS_Y = 102.5   # bus de AVCC por el borde de arriba
# Colocación: referencia -> (x, y, giro). La señal va de izquierda a derecha: la célula (J2), el
# ajuste de cero, A1 y A2 (U1), el diferencial y la referencia (U2), el filtro y J1.
PLACEMENT: dict[str, tuple[float, float, float]] = {
    "J2": (103.5, 110.5, 0), "RV1": (109.58, 134.5, 0), "R3": (107.04, 129.3, 90),
    "JP1": (112.0, 117.635, 0), "R14": (115.0, 121.5, 270), "U1": (124.0, 117.0, 0),
    "R6": (117.0, 115.73, 270), "R5": (131.0, 117.0, 270), "R4": (124.0, 121.8, 180),
    "C1": (128.0, 113.0, 0), "R8": (134.5, 117.635, 0), "R7": (136.0, 112.288, 270),
    "U2": (141.0, 117.0, 0), "R9": (139.0, 113.2, 0), "C9": (139.5, 110.7, 0),
    "R10": (139.0, 122.6, 0), "C10": (139.0, 125.0, 0), "C2": (146.0, 113.0, 0),
    "R11": (149.5, 116.0, 270), "R12": (146.0, 122.0, 270), "C11": (148.3, 122.0, 270),
    "R13": (150.5, 108.0, 0), "C13": (152.5, 120.5, 270), "C3": (150.5, 104.0, 0),
    "J1": (156.5, 112.0, 0), "H1": (121.0, 136.0, 0), "H2": (156.0, 136.0, 0),
    "TP1": (135.0, BUS_Y, 0), "TP2": (118.0, 127.0, 0), "TP3": (108.5, 113.04, 0),
    "TP4": (132.6, 113.6, 0), "TP5": (124.0, 109.5, 0), "TP6": (146.6, 117.0, 0),
    "TP7": (142.0, 108.0, 0), "TP8": (154.4, 108.0, 0), "TP9": (105.0, 106.0, 0),
}
# Serigrafía: el nombre de cada nudo junto a su punto de prueba y lo que hace falta en la mesa.
SILK_LABELS = (
    ("AVCC", (138.5, 104.2)), ("OUTP", (118.0, 129.2)), ("OUTN", (108.5, 111.0)),
    ("O1", (132.6, 111.6)), ("O2", (124.0, 107.6)), ("REF", (146.6, 115.4)),
    ("O3", (142.0, 106.2)), ("ADC", (154.4, 106.2)), ("GND", (108.6, 106.0)),
    ("CAL", (112.0, 122.8)), ("CERO", (115.5, 134.5)),
    ("J1 ATmega: 1 AVCC  2 GND  3 ADC0  4 GND", (137.0, 130.6)),
    ("J2 célula: 1 E+  2 S-  3 S+  4 E-", (137.0, 132.4)),
)
# AVCC (0,5 mm) baja por el borde izquierdo (EDGE_X) y sigue por el de abajo (LOW_Y) al trimmer.
EDGE_X, LOW_Y, AVCC_WIDTH = 101.3, 138.0, 0.5


def board(out: Path) -> None:
    pcb = Board(out, NAME, Rules(track_width=0.3))
    pcb.outline_rect(100, 100, 60, 40)
    for ref, (x, y, rotation) in PLACEMENT.items():
        footprint = pcb.place(ref, (x, y), rotation=rotation)
        # Las referencias, al dibujo de montaje (F.Fab): la serigrafía lleva lo de la mesa.
        footprint.Reference().SetLayer(pcb.layer("F.Fab"))
    for a, b, through in ROUTES:
        pcb.connect(a, b, through=through)
    route_supply(pcb)
    for text, at in SILK_LABELS:
        pcb.text(text, at, size=0.8)
    pcb.text("Báscula: etapa analógica, v1", (137.0, 135.0), size=1.2)
    pcb.zone("GND", "F.Cu")
    pcb.zone("GND", "B.Cu")
    pcb.save()


# Pistas de señal (0,3 mm, cara de arriba): de un pad a otro, por los puntos intermedios.
type Pad = tuple[str, str]
ROUTES: tuple[tuple[Pad, Pad, tuple[Point, ...]], ...] = (
    # La célula, el shunt de calibración y el ajuste de cero; OUTP rodea U1 por debajo.
    (("J2", "2"), ("TP3", "1"), ()), (("TP3", "1"), ("JP1", "1"), ((112.0, 113.04),)),
    (("JP1", "1"), ("U1", "3"), ()), (("JP1", "2"), ("R14", "1"), ((115.0, 120.175),)),
    (("J2", "3"), ("R3", "2"), ((106.0, 115.58), (106.0, 127.0), (107.04, 127.0))),
    (("R3", "2"), ("TP2", "1"), ((107.04, 127.0),)), (("RV1", "2"), ("R3", "1"), ()),
    (("TP2", "1"), ("U1", "5"), ((128.5, 127.0), (128.5, 118.905))),
    # La masa del trimmer va a la del puente por su propia pista (capítulo 20).
    (("J2", "4"), ("RV1", "3"), ((103.5, 134.5),)),
    # A1 y A2: realimentación, RG (R4) por debajo del chip y las salidas.
    (("U1", "1"), ("R6", "1"), ((117.0, 115.095),)),
    (("U1", "2"), ("R6", "2"), ((117.0, 116.365),)),
    (("U1", "7"), ("R5", "1"), ((131.0, 116.365),)),
    (("U1", "6"), ("R5", "2"), ((131.0, 117.635),)),
    (("U1", "2"), ("R4", "2"), ((123.088, 116.365),)),
    (("U1", "6"), ("R4", "1"), ((124.912, 117.635),)),
    (("R6", "1"), ("TP5", "1"), ((117.0, 109.5),)), (("TP5", "1"), ("R7", "1"), ((136.0, 109.5),)),
    (("R5", "1"), ("R8", "1"), ((132.6, 116.088), (132.6, 117.635))),
    (("R5", "1"), ("TP4", "1"), ((132.6, 116.088),)),
    # A3, el diferencial filtrado, y A4, la referencia.
    (("R8", "2"), ("U2", "3"), ()), (("R7", "2"), ("R9", "1"), ((136.0, 113.2),)),
    (("R7", "2"), ("U2", "2"), ((136.0, 116.365),)),
    (("R9", "1"), ("C9", "1"), ((138.088, 110.7),)),
    (("U2", "1"), ("R9", "2"), ((139.912, 115.095),)),
    (("R9", "2"), ("C9", "2"), ((139.912, 110.7),)),
    (("U2", "3"), ("R10", "1"), ((136.6, 117.635), (136.6, 122.6))),
    (("R10", "1"), ("C10", "1"), ((138.088, 125.0),)),
    (("U2", "6"), ("R10", "2"), ((140.6, 117.635), (140.6, 122.6))),
    (("R10", "2"), ("C10", "2"), ((139.912, 125.0),)),
    (("U2", "7"), ("U2", "6"), ((144.9, 116.365), (144.9, 117.635))),
    (("U2", "6"), ("TP6", "1"), ((144.9, 117.635), (144.9, 117.0))),
    (("U2", "5"), ("R12", "1"), ((146.0, 118.905),)),
    (("R12", "1"), ("C11", "1"), ((146.0, 118.905), (148.3, 118.905))),
    (("C11", "1"), ("R11", "2"), ((148.3, 118.905), (149.5, 118.905))),
    # O3 hasta R13, el filtro de la entrada del ADC y J1.
    (("C9", "2"), ("TP7", "1"), ((139.912, 108.0),)), (("TP7", "1"), ("R13", "1"), ()),
    (("R13", "2"), ("TP8", "1"), ()), (("J1", "3"), ("C13", "1"), ((152.5, 117.08),)),
    (("R13", "2"), ("J1", "3"), ((152.5, 108.0), (152.5, 117.08))),
    # C13 se une a la masa de J1, la que llega a la patilla GND del ADC (capítulo 20).
    (("C13", "2"), ("J1", "4"), ((152.5, 122.4), (156.5, 122.4))),
)


def route_supply(pcb: Board) -> None:
    """AVCC desde J1 por los bordes; dos saltos cortos por la cara de abajo."""
    w = AVCC_WIDTH
    pcb.connect(("J1", "1"), ("TP1", "1"), width=w, through=[(158.6, 112.0), (158.6, BUS_Y)])
    pcb.connect(("TP1", "1"), ("J2", "1"), width=w, through=[(EDGE_X, BUS_Y), (EDGE_X, 110.5)])
    pcb.connect(("J2", "1"), ("RV1", "1"), width=w,
                through=[(EDGE_X, 110.5), (EDGE_X, LOW_Y), (109.58, LOW_Y)])
    pcb.track([pcb.pad("C3", "1"), (149.025, BUS_Y)], net="/AVCC", width=w)
    for x, top, bottom, ref in ((127.05, 108.3, 110.7, "C1"), (145.05, 106.6, 109.4, "C2")):
        pcb.track([(x, BUS_Y), (x, top)], net="/AVCC", width=w)
        pcb.via((x, top), net="/AVCC")
        pcb.track([(x, top), (x, bottom)], net="/AVCC", width=w, layer="B.Cu")
        pcb.via((x, bottom), net="/AVCC")
        pcb.track([(x, bottom), pcb.pad(ref, "1")], net="/AVCC", width=w)
    pcb.connect(("U1", "8"), ("C1", "1"), through=[(126.475, 113.0)])
    pcb.connect(("U2", "8"), ("C2", "1"), through=[(143.475, 113.0)])
    pcb.track([(145.05, 110.4), (149.5, 110.4), pcb.pad("R11", "1")], net="/AVCC")
    for ref, pad, at in GND_STUBS:
        pcb.via(at, net="GND")
        pcb.track([pcb.pad(ref, pad), at], net="GND")


# Vías a masa junto a cada pad de masa de los componentes de montaje superficial.
GND_STUBS = (
    ("U1", "4", (119.6, 118.905)), ("U2", "4", (138.9, 120.4)), ("C1", "2", (128.95, 111.6)),
    ("C2", "2", (146.95, 111.6)), ("R14", "2", (115.0, 124.0)), ("R12", "2", (146.0, 124.4)),
    ("C11", "2", (148.3, 124.4)), ("C3", "2", (151.975, 106.0)),
)


def build(out: Path) -> None:
    schematic(out)
    board(out)
