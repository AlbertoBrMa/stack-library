"""Capítulo 16: la placa del buck con los puntos de medida y de siembra de averías."""

from pathlib import Path

from figures.rel_diag import Mark, Window, marked_board

BOARD = Path(__file__).resolve().parents[3] / "pcb" / "designs" / "buck" / "buck.kicad_pcb"
MARKS = [
    Mark("1", 106.0, 104.6, "J1: entrada de 12 V desde la fuente con límite"),
    Mark("2", 144.4, 132.4, "TP2 (VOUT) y TP3 (GND): salida y rizado, con el muelle"),
    Mark("3", 118.0, 113.6, "lengüeta de M1 = SW: la punta, nunca la pinza de masa"),
    Mark("4", 126.8, 117.2, "D1 (SS34): se levanta un extremo en B1"),
    Mark("5", 138.4, 118.4, "C4 (100 \N{MICRO SIGN}F, polímero): 1 Ω en serie en B2"),
    Mark("6", 104.0, 136.0, "J3: PWM en la 2 y masa en la 3"),
    Mark("7", 112.6, 111.6, "TP1: masa para la pinza del osciloscopio"),
]


def draw() -> str:
    return marked_board(BOARD, Window(100.0, 100.0, 155.0, 140.0, scale=11.0), MARKS)
