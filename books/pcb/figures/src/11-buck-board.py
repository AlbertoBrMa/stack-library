"""Capítulo 11: la placa del buck de referencia, leída de su .kicad_pcb (las dos caras)."""

from pathlib import Path

from figures import kicad_view

BOARD = Path(__file__).resolve().parents[2] / "designs" / "buck" / "buck.kicad_pcb"


def draw() -> str:
    return kicad_view.board_figure(BOARD, kicad_view.View(scale=12))
