"""Capítulo 9: dentro del ATmega328P (flash, CPU, bus de datos, memorias y periféricos)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BG, MUTED, PLAIN, WARM, Tone

WIDTH = 620
BUS_Y = 170
TOP_Y = 62
TOP_H = 64
LOW_Y = 214
LOW_H = 60
GROUP_BOTTOM = 300

GROUP = Tone(BG, ACCENT.stroke, ACCENT.text)


def draw() -> str:
    d = BlockDiagram(WIDTH, 350)
    d.group(10, 10, WIDTH - 20, GROUP_BOTTOM - 10, "ATmega328P", tone=GROUP)
    flash = d.box(30, TOP_Y, 120, TOP_H, "Flash 32 KB", ["programa"], tone=WARM)
    cpu = d.box(190, TOP_Y, 170, TOP_H, "CPU AVR", ["32 registros, ALU"], tone=ACCENT)
    d.arrow(flash.right(), cpu.left())
    d.bus(30, WIDTH - 30, BUS_Y, color=ACCENT.stroke)
    d.label(354, BUS_Y - 18, "bus de datos de 8 bits")
    d.arrow(cpu.bottom(), (cpu.bottom()[0], BUS_Y - 7), both=True)
    for x, w, title, size in ((390, 84, "SRAM", "2 KB"), (490, 100, "EEPROM", "1 KB")):
        memory = d.box(x, TOP_Y, w, TOP_H, title, [size], tone=PLAIN)
        d.arrow(memory.bottom(), (memory.bottom()[0], BUS_Y - 7), both=True)
    peripherals = [
        (30, 96, "Puertos", ["B, C, D"]),
        (138, 132, "Temporizadores", ["0, 1 y 2"]),
        (282, 128, "Serie", ["UART, SPI, TWI"]),
        (422, 84, "ADC", ["10 bits"]),
    ]
    for x, w, title, lines in peripherals:
        box = d.box(x, LOW_Y, w, LOW_H, title, lines, tone=PLAIN)
        d.arrow(box.top(), (box.top()[0], BUS_Y + 7), both=True)
        pins = (box.bottom()[0], GROUP_BOTTOM + 22)
        if title == "ADC":  # solo entradas analógicas
            d.arrow(pins, box.bottom())
        else:
            d.arrow(box.bottom(), pins, both=True)
    others = d.box(518, LOW_Y, 72, LOW_H, "…", ["y más"], tone=MUTED)
    d.arrow(others.top(), (others.top()[0], BUS_Y + 7), both=True)
    d.label(WIDTH / 2, GROUP_BOTTOM + 36, "patillas", size=14)
    return d.svg()
