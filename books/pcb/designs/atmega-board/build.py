"""Placa con ATmega328P del capítulo 16: la placa de referencia del capítulo 15, tal cual.

ATmega328P-AU a 5 V desde un USB-C (5,1 kΩ en CC1 y CC2), conversor CH340C, cristal de 16 MHz de
12 pF de carga con dos condensadores de 15 pF, 100 nF en cada VCC, AVCC filtrada con 10 uH y
100 nF y amortiguada con 10 Ω y 1 uF, 100 nF en AREF, reset con 10 kΩ, un 1N4148 a VCC y 100 nF
al DTR del CH340C a través de un puente de soldadura que se corta para usar debugWIRE, conector
ISP de 2x3, LED en PB5 con 1 kΩ y dos tiras de pines con las patillas libres.

Cuatro capas con el apilado de referencia del libro: L1 (F.Cu) componentes y señales, L2 (In1.Cu)
plano de masa, L3 (In2.Cu) plano de +5 V y L4 (B.Cu) unas pocas pistas lentas.
"""

import sys
from pathlib import Path

from kicad.board import Board, vec
from kicad.rules import Rules

sys.path.insert(0, str(Path(__file__).resolve().parent))
from atmega_sheet import NAME, schematic

RULES = Rules(track_width=0.25, min_track_width=0.15, clearance=0.15, via_diameter=0.6,
              via_drill=0.3, copper_layers=4)
F, B = "F.Cu", "B.Cu"  # L1 y L4; L2 (In1.Cu) es el plano de masa y L3 (In2.Cu), el de +5 V

# (referencia, (x, y), giro) de cada huella, en mm sobre la hoja.
PLACES = [
    ("J1", (104.05, 118.3), 270), ("R1", (111.2, 112.5), 270), ("R2", (111.2, 124.2), 270),
    ("C1", (105.0, 111.5), 0), ("U2", (119.0, 118.27), 0), ("C2", (121.475, 111.5), 90),
    ("C3", (113.8, 117.635), 180), ("U1", (134.0, 117.0), 0), ("C7", (126.4, 116.6), 180),
    ("C8", (126.4, 118.2), 180), ("Y1", (126.5, 121.6), 90), ("C5", (123.6, 121.6), 270),
    ("C6", (127.35, 125.3), 270), ("C4", (125.8, 109.3), 0), ("JP1", (129.0, 109.3), 0),
    ("R3", (133.6, 108.0), 270), ("D1", (137.2, 108.775), 180),
    ("C11", (142.0, 116.6), 90), ("C9", (143.5, 118.2), 90), ("L1", (146.6, 119.0), 180),
    ("R4", (143.5, 121.4), 270), ("C10", (145.8, 122.2), 0),
    ("R5", (141.3, 124.0), 270), ("D2", (141.3, 127.0), 90), ("J2", (144.0, 126.5), 0),
    ("J3", (120.0, 135.5), 90), ("J4", (155.5, 106.0), 0),
]

# Pistas: (red, capa, ancho o None, [puntos]); un punto "U1.7" es el centro de ese pad.
type Pt = tuple[float, float] | str
TRACKS: list[tuple[str, str, float | None, list[Pt]]] = [
    # USB: el par sale de A6/A7; B6 se une a A6 por detrás de los pads y B7 a A7 por L4.
    ("USB_DP", F, 0.25, ["J1.A6", (109.6, 118.05), (110.45, 118.9), "U2.5"]),
    ("USB_DM", F, 0.25, ["J1.A7", (109.4, 118.55), (110.25, 119.4), (115.0, 119.4), "U2.6"]),
    ("USB_DP", F, 0.2, [(107.37, 118.05), (106.9, 118.05), (106.9, 119.05), (107.37, 119.05)]),
    ("USB_DM", F, 0.2, [(107.37, 117.55), (106.4, 117.2)]),
    ("USB_DM", B, 0.2, [(106.4, 117.2), (110.8, 117.2), (110.8, 119.4), (111.6, 120.2)]),
    ("USB_DM", F, 0.2, [(111.6, 120.2), (111.6, 119.4)]),
    ("CC1", F, None, ["J1.A5", (110.2, 117.05), (110.2, 112.4), "R1.1"]),
    ("CC2", F, None, ["J1.B5", (110.2, 120.05), (110.2, 122.9), "R2.1"]),
    # CH340C: V3, alimentación y la UART, que cruza por L4.
    ("V3", F, None, ["U2.4", "C3.1"]), ("+5V", F, None, ["U2.16", "C2.1"]),
    ("GND", F, None, ["U2.1", (116.525, 112.85)]),
    ("RXD", F, None, ["U2.2", (113.6, 115.095)]), ("TXD", F, None, ["U2.3", (114.6, 116.365)]),
    ("RXD", B, None, [(113.6, 115.095), (113.6, 104.5), (132.8, 104.5), (132.8, 110.6)]),
    ("TXD", B, None, [(114.6, 116.365), (114.6, 105.2), (132.0, 105.2), (132.0, 111.4)]),
    ("RXD", F, None, [(132.8, 110.6), "U1.30"]), ("TXD", F, None, [(132.0, 111.4), "U1.31"]),
    # Reset: DTR -> C4 -> JP1 -> RESET, con R3 y D1 junto a la patilla 29.
    ("DTR", F, None, ["U2.13", (123.6, 117.635), (123.6, 109.3), "C4.1"]),
    ("DTR_C", F, None, ["C4.2", "JP1.1"]),
    ("RESET", F, None, ["JP1.2", (133.6, 109.3)]),
    ("RESET", F, None, ["U1.29", (133.6, 109.3), "R3.2", "D1.2"]),
    ("RESET", B, None, [(133.6, 110.0), (133.6, 132.5), (143.0, 132.5), "J2.5"]),
    # Desacoplo del ATmega: cada VCC a su condensador y cada GND a la masa de ese condensador.
    ("+5V", F, None, ["U1.4", "C7.1"]), ("+5V", F, None, ["U1.6", "C8.1"]),
    ("GND", F, None, ["U1.3", (125.625, 115.8), "C7.2"]),
    ("GND", F, None, ["U1.5", (125.625, 117.4), "C8.2"]),
    # Cristal: la isla del oscilador.
    ("XTAL1", F, None, ["C5.1", "Y1.3", (125.65, 119.0), "U1.7"]),
    ("XTAL2", F, None, ["C6.1", "Y1.1", (128.6, 122.7), (128.6, 119.8), "U1.8"]),
    ("GND", F, None, ["C5.2", (123.6, 126.075), "C6.2"]),
    ("GND", F, None, ["Y1.4", (125.65, 126.075)]),
    # AVCC, AREF y la masa del ADC (patilla 21).
    ("AVCC", F, None, ["U1.18", "C9.1", "L1.2"]), ("AVCC", F, None, ["C9.1", "R4.1"]),
    ("AVCC_RC", F, None, ["R4.2", "C10.1"]),
    ("AREF", F, None, ["U1.20", "C11.1"]),
    ("GND", F, None, ["U1.21", (142.0, 116.6), "C11.2", (143.5, 115.825), "C9.2"]),
    ("ADC6", F, None, ["U1.19", (139.9, 118.2)]), ("ADC7", F, None, ["U1.22", (139.9, 115.8)]),
    ("ADC7", B, None, [(139.9, 115.8), (146.5, 115.8), (153.0, 122.3), "J4.8"]),
    ("ADC6", B, None, [(139.9, 118.2), (145.5, 118.2), (152.5, 125.2), "J4.9"]),
    # SCK con el LED y el ISP; MOSI y MISO por L4 hasta el conector.
    ("SCK", F, None, ["U1.17", (140.4, 119.8), (140.4, 128.3), (141.14, 129.04), "J2.3"]),
    ("SCK", F, None, [(140.4, 123.175), "R5.1"]), ("LED_A", F, None, ["R5.2", "D2.2"]),
    ("MOSI", F, None, ["U1.15", (136.0, 122.8)]), ("MISO", F, None, ["U1.16", (136.8, 123.6)]),
    ("MOSI", B, None, [(136.0, 122.8), (136.0, 124.6), (141.71, 130.31), (145.3, 130.31), "J2.4"]),
    ("MISO", B, None, [(136.8, 123.6), (139.7, 126.5), "J2.1"]),
    # Patillas libres a las tiras de pines.
    ("PC5", F, None, ["U1.28", (134.4, 110.1), (152.4, 110.1), (152.4, 108.54), "J4.2"]),
    ("PC4", F, None, ["U1.27", (135.2, 110.6), (154.0, 110.6), "J4.3"]),
    ("PC3", F, None, ["U1.26", (136.0, 111.1), (151.8, 111.1), (151.8, 113.62), "J4.4"]),
    ("PC2", F, None, ["U1.25", (136.8, 111.6), (151.2, 111.6), (151.2, 116.16), "J4.5"]),
    ("PC1", F, None, ["U1.24", (150.6, 114.2), (150.6, 118.7), "J4.6"]),
    ("PC0", F, None, ["U1.23", (150.0, 115.0), (150.0, 121.24), "J4.7"]),
    ("PD2", F, None, ["U1.32", (131.2, 111.6)]),
    ("PD3", F, None, ["U1.1", (128.4, 114.2)]), ("PD4", F, None, ["U1.2", (127.6, 115.0)]),
    ("PD2", B, None, [(131.2, 111.6), (121.6, 111.6), (121.6, 133.0), "J3.2"]),
    ("PD3", B, None, [(128.4, 114.2), (128.4, 112.4), (122.1, 112.4), (122.1, 132.0),
                      (125.08, 133.0), "J3.3"]),
    ("PD4", B, None, [(127.6, 115.0), (127.6, 113.2), (122.6, 113.2), (122.6, 131.0),
                      (127.62, 133.0), "J3.4"]),
    ("PD5", F, None, ["U1.9", (131.2, 126.0), (130.16, 127.04), "J3.5"]),
    ("PD6", F, None, ["U1.10", (132.0, 126.0), (132.7, 126.7), "J3.6"]),
    ("PD7", F, None, ["U1.11", (132.8, 125.5), (135.24, 127.94), "J3.7"]),
    ("PB0", F, None, ["U1.12", (133.6, 125.0), (137.78, 129.18), "J3.8"]),
    ("PB1", F, None, ["U1.13", (134.4, 124.5), (140.32, 130.42), "J3.9"]),
    ("PB2", F, None, ["U1.14", (135.2, 124.0), (142.86, 131.66), "J3.10"]),
]
# Vías a los planos (masa en L2, +5 V en L3) y vías de señal, con la pista corta que las une.
VIAS: list[tuple[str, Pt, Pt]] = [
    ("+5V", "J1.A4", (109.35, 115.85)), ("+5V", "J1.A9", (109.35, 120.75)),
    ("GND", "J1.A1", (109.35, 114.85)), ("GND", "J1.B1", (109.35, 121.75)),
    ("+5V", "C1.1", (104.05, 110.1)), ("GND", "C1.2", (105.95, 110.1)),
    ("GND", "R1.2", (112.3, 113.325)), ("GND", "R2.2", (111.2, 126.0)),
    ("GND", "C3.2", (112.1, 117.635)), ("GND", "C2.2", (121.475, 109.8)),
    ("+5V", "C2.1", (120.4, 112.275)), ("GND", "U2.1", (116.525, 112.85)),
    ("+5V", "U1.4", (128.25, 116.6)), ("+5V", "U1.6", (128.25, 118.2)),
    ("GND", "C7.2", (124.7, 116.6)), ("GND", "C8.2", (124.7, 118.2)),
    ("GND", "Y1.2", "Y1.2"), ("GND", "Y1.4", (125.65, 124.6)),
    ("+5V", "R3.1", (133.6, 106.2)), ("+5V", "D1.1", (140.0, 108.775)),
    ("GND", "C9.2", (144.4, 116.4)), ("+5V", "L1.1", (148.9, 119.6)),
    ("GND", "C10.2", (147.4, 122.2)), ("GND", "D2.1", (142.6, 127.9)),
    ("USB_DM", (106.4, 117.2), (106.4, 117.2)), ("USB_DM", (111.6, 120.2), (111.6, 120.2)),
    ("RXD", (113.6, 115.095), (113.6, 115.095)), ("TXD", (114.6, 116.365), (114.6, 116.365)),
    ("RXD", (132.8, 110.6), (132.8, 110.6)), ("TXD", (132.0, 111.4), (132.0, 111.4)),
    ("RESET", (133.6, 110.0), (133.6, 110.0)), ("ADC6", (139.9, 118.2), (139.9, 118.2)),
    ("ADC7", (139.9, 115.8), (139.9, 115.8)), ("MOSI", (136.0, 122.8), (136.0, 122.8)),
    ("MISO", (136.8, 123.6), (136.8, 123.6)), ("PD2", (131.2, 111.6), (131.2, 111.6)),
    ("PD3", (128.4, 114.2), (128.4, 114.2)), ("PD4", (127.6, 115.0), (127.6, 115.0)),
]

# Referencias que no caben en su sitio por defecto: nueva posición, o None para dejarlas solo en
# la capa de fabricación (F.Fab), donde las ve el plano de montaje.
REFS: dict[str, tuple[float, float] | None] = {
    "U1": (134.0, 117.0), "U2": (119.0, 118.27), "C10": (145.8, 123.6), "R4": (142.2, 121.4),
    "C9": (145.6, 117.2), "Y1": (127.2, 127.5), "C5": (123.4, 127.5), "C6": (129.2, 125.3),
    "C7": (126.0, 114.9), "C8": None, "R3": (132.1, 107.4), "J2": (149.8, 130.0),
}


def point(pcb: Board, p: Pt) -> tuple[float, float]:
    if isinstance(p, str):
        ref, number = p.split(".")
        return pcb.pad(ref, number)
    return p


def net_name(net: str) -> str:
    """Las etiquetas locales del esquema dan redes «/NOMBRE»; las de alimentación, no."""
    return net if net in {"+5V", "GND"} else f"/{net}"


def board(out: Path) -> None:
    pcb = Board(out, NAME, RULES)
    pcb.outline_rect(100, 100, 58, 38)
    for ref, at, rotation in PLACES:
        pcb.place(ref, at, rotation=rotation)
    for net, layer, width, pts in TRACKS:
        pcb.track([point(pcb, p) for p in pts], net=net_name(net), width=width, layer=layer)
    for net, start, end in VIAS:
        a, b = point(pcb, start), point(pcb, end)
        if a != b:
            pcb.track([a, b], net=net_name(net), width=0.4)
        pcb.via(b, net=net_name(net))
    for ref, where in REFS.items():
        field = pcb.footprint(ref).Reference()
        if where is None:
            field.SetLayer(pcb.layer("F.Fab"))
        else:
            field.SetPosition(vec(where))
    pcb.zone("GND", "In1.Cu")
    pcb.zone("+5V", "In2.Cu")
    pcb.save()


def build(out: Path) -> None:
    schematic(out)
    board(out)
