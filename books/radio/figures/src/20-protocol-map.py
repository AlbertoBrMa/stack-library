"""Capítulo 20: cuatro protocolos de corta distancia, con su banda, alcance y velocidad."""

from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

WIDTH: Final = 680.0
BOX_W: Final = 300.0
BOX_H: Final = 96.0
GAP_X: Final = 40.0
GAP_Y: Final = 36.0
MARGIN: Final = 10.0


def draw() -> str:
    rows = 2
    d = BlockDiagram(WIDTH, MARGIN * 2 + rows * BOX_H + GAP_Y)
    left = MARGIN + 10.0
    right = left + BOX_W + GAP_X
    top = MARGIN
    bottom = top + BOX_H + GAP_Y
    d.box(
        left,
        top,
        BOX_W,
        BOX_H,
        "BLE (Bluetooth de baja energía)",
        ["2,4 GHz: 40 canales de 2 MHz", "1 o 2 Mb/s; decenas de metros"],
        tone=ACCENT,
    )
    d.box(
        right,
        top,
        BOX_W,
        BOX_H,
        "Wi-Fi (IEEE 802.11)",
        ["2,4 y 5 GHz: canales de 20 MHz", "Mb/s o más; decenas de metros"],
        tone=PLAIN,
    )
    d.box(
        left,
        bottom,
        BOX_W,
        BOX_H,
        "IEEE 802.15.4 (Thread, Zigbee)",
        ["2,4 GHz: 16 canales de 5 MHz", "250 kb/s; malla de nodos"],
        tone=ACCENT,
    )
    d.box(
        right,
        bottom,
        BOX_W,
        BOX_H,
        "LoRa (LoRaWAN)",
        ["868 MHz (Europa): chirp de banda", "0,3 a 11 kb/s; kilómetros"],
        tone=WARM,
    )
    return d.svg()
