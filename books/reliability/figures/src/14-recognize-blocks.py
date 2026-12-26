"""Capítulo 14: los bloques típicos de un microcontrolador en la placa atmega-board."""

from pathlib import Path

from figures.rel_diag import Mark, Window, marked_board

BOARD = (Path(__file__).resolve().parents[3] / "pcb" / "designs" / "atmega-board"
         / "atmega-board.kicad_pcb")
MARKS = [
    Mark("1", 104.0, 113.0, "entrada: USB-C J1 con R1 y R2 de 5,1 kΩ en CC"),
    Mark("2", 119.0, 113.5, "USB-serie: U2 (CH340C) con su condensador C3"),
    Mark("3", 134.0, 117.0, "microcontrolador U1, con C7 y C8 pegados a VCC"),
    Mark("4", 126.5, 125.5, "cristal Y1 de 16 MHz con C5 y C6 de 15 pF"),
    Mark("5", 136.0, 106.0, "reset: R3 de 10 kΩ, el diodo D1 y C4 desde DTR"),
    Mark("6", 144.0, 131.0, "ISP J2 de 2\N{MULTIPLICATION SIGN}3 y el LED D2 con R5"),
    Mark("7", 149.5, 119.0, "filtro de AVCC: L1, R4 de 10 Ω, C9 y C10"),
]


def draw() -> str:
    return marked_board(BOARD, Window(100.0, 100.0, 158.0, 138.0, scale=10.5), MARKS,
                        layers=("F.Cu",))
