"""Capítulo 22: de la ley al equipo: cómo llega a tu placa la norma de espectro."""

import itertools
from typing import Final

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

WIDTH: Final = 600.0
BOX_W: Final = 460.0
BOX_H: Final = 58.0
GAP: Final = 34.0
MARGIN: Final = 10.0


def draw() -> str:
    steps = [
        (
            "Ley General de Telecomunicaciones",
            ["Ley 11/2022, de 28 de junio, General de Telecomunicaciones"],
            PLAIN,
        ),
        (
            "Cuadro Nacional de Atribución de Frecuencias",
            ["Orden TDF/732/2026 (BOE de 17 de julio de 2026)"],
            PLAIN,
        ),
        ("ERC/REC 70-03 (CEPT)", ["bandas, potencia y ciclo de trabajo de los SRD"], ACCENT),
        ("EN 300 220 y EN 300 328 (ETSI)", ["ensayos que demuestran el cumplimiento"], ACCENT),
        ("Tu equipo", ["declaración de conformidad y marcado CE"], WARM),
    ]
    height = MARGIN * 2 + len(steps) * BOX_H + (len(steps) - 1) * GAP
    d = BlockDiagram(WIDTH, height)
    x = (WIDTH - BOX_W) / 2
    boxes = []
    for i, (title, lines, tone) in enumerate(steps):
        y = MARGIN + i * (BOX_H + GAP)
        boxes.append(d.box(x, y, BOX_W, BOX_H, title, lines, tone=tone))
    for upper, lower in itertools.pairwise(boxes):
        d.arrow(upper.bottom(), lower.top())
    return d.svg()
