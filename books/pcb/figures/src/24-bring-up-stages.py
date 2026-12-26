"""Capítulo 24: la puesta en marcha por etapas, con la corriente esperada en cada una."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, MUTE, PLAIN, WARM

WIDTH, BOX_X, BOX_W, BOX_H, GAP = 640, 20, 420, 50, 16
STAGES = (
    ("1. Placa desnuda", "VBUS y VCC sin continuidad con masa", "sin alimentar", PLAIN),
    ("2. Montada, sin alimentar", "lupa; VCC\N{EN DASH}GND sube al cargar 11,4 \N{MICRO SIGN}F",
     "sin alimentar", PLAIN),
    ("3. Fuente a 5 V, límite 100 mA", "fusibles de fábrica: RC interno a 1 MHz", "≈ 1 mA", ACCENT),
    ("4. Programador ISP", "firma 1E 95 0F; fusible bajo 0xF7 (cristal)", "≈ 10 mA", ACCENT),
    ("5. Cable USB", "el CH340C aparece como 1a86:7523", "+12 mA típ.", WARM),
    ("6. Firmware de prueba", "el LED parpadea a su ritmo; la UART responde", "+3 mA (LED)", WARM),
)


def draw() -> str:
    height = 40 + len(STAGES) * (BOX_H + GAP) + 24
    d = BlockDiagram(WIDTH, height)
    d.label(BOX_X + BOX_W + 100, 18, "corriente esperada", color=BLUE, weight="600")
    y = 34.0
    previous = None
    for title, detail, current, tone in STAGES:
        box = d.box(BOX_X, y, BOX_W, BOX_H, title, [detail], tone=tone)
        d.label(BOX_X + BOX_W + 100, y + BOX_H / 2, current, color=BLUE, size=14)
        if previous is not None:
            d.arrow(previous.bottom(), box.top())
        previous = box
        y += BOX_H + GAP
    d.label(WIDTH / 2, y + 2, "si una medida no coincide, se para y se busca antes de seguir",
            color=MUTE)
    return d.svg()
