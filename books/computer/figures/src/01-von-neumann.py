"""Capítulo 1: la arquitectura de von Neumann (CPU, memoria y E/S unidas por un bus)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, PLAIN, WARM

WIDTH = 440
BUS_Y = 196


def draw() -> str:
    d = BlockDiagram(WIDTH, 350)
    cpu = d.group(26, 10, WIDTH - 52, 140, "CPU", tone=ACCENT)
    d.box(40, 52, 140, 78, "Unidad de control", ["lleva el contador", "de programa (PC)"])
    d.box(190, 52, 106, 78, "ALU", ["suma, compara,", "opera con bits"])
    d.box(306, 52, 94, 78, "Registros", ["R0, R1, …"])
    d.bus(10, WIDTH - 10, BUS_Y)
    d.label(WIDTH / 2, BUS_Y + 22, "bus: direcciones, datos y control")
    d.arrow(cpu.bottom(), (cpu.bottom()[0], BUS_Y - 7), both=True)
    memory_lines = ["programa y datos,", "en casillas numeradas"]
    memory = d.box(14, 250, 196, 86, "Memoria", memory_lines, tone=PLAIN)
    io_lines = ["disco, red,", "teclado, pantalla"]
    io = d.box(230, 250, 196, 86, "Entrada y salida", io_lines, tone=WARM)
    for box in (memory, io):
        d.arrow(box.top(), (box.top()[0], BUS_Y + 7), both=True)
    return d.svg()
