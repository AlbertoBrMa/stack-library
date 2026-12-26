"""Capítulo 3: la placa del diseño de ejemplo led-demo, leída de su .kicad_pcb."""

from pathlib import Path

from figures import kicad_view

BOARD = Path(__file__).resolve().parents[2] / "designs" / "led-demo" / "led-demo.kicad_pcb"


def draw() -> str:
    return kicad_view.board_figure(BOARD, kicad_view.View(scale=18))
