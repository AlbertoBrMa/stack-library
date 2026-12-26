"""Capítulo 16: la placa atmega-board con los puntos de medida y de siembra de averías."""

from pathlib import Path

from figures.rel_diag import Mark, Window, marked_board

BOARD = (Path(__file__).resolve().parents[3] / "pcb" / "designs" / "atmega-board"
         / "atmega-board.kicad_pcb")
MARKS = [
    Mark("1", 145.3, 129.0, "J2 (ISP): fuente de 5 V por 2 y 6; RESET en la 5"),
    Mark("2", 124.6, 116.6, "C7, junto a las patillas 3 (GND) y 4 (VCC): puente A4"),
    Mark("3", 127.35, 127.2, "C6, 15 pF en XTAL2: se desuelda en A1"),
    Mark("4", 131.4, 108.0, "R3, 10 kΩ de RESET a +5 V: 10 Ω en A2"),
    Mark("5", 146.6, 116.8, "L1, filtro de AVCC (con C9): sin soldar en A3"),
    Mark("6", 105.0, 109.2, "C1, 10 \N{MICRO SIGN}F: el punto del raíl más alejado del ATmega"),
]


def draw() -> str:
    return marked_board(BOARD, Window(100.0, 100.0, 158.0, 138.0, scale=10.5), MARKS,
                        layers=("F.Cu",))
