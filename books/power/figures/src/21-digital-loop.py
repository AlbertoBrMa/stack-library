"""Capítulo 21: el lazo digital del buck con el ATmega328P, en bloques."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, WARM

MU = "\N{MICRO SIGN}"


def draw() -> str:
    d = BlockDiagram(680, 330)
    d.group(30, 120, 450, 200, "ATmega328P", tone=ACCENT)
    drv = d.box(120, 30, 150, 60, "Driver", ["de lado alto (cap. 8)"])
    buck = d.box(330, 30, 170, 60, "Buck de referencia", ["12 V a 5 V, 1 A"])
    d.arrow(drv.right(), buck.left())
    d.arrow(buck.right(), (676, 60))
    d.label(560, 48, "Vout")
    div = d.box(520, 150, 140, 50, "Divisor 10k/10k", ["Vout / 2"])
    d.arrow((668, 60), (668, 120), (590, 120), div.top())
    adc_lines = [f"cada 50 {MU}s, en 26 {MU}s", "código 0\N{EN DASH}1023"]
    adc = d.box(340, 160, 125, 64, "ADC0", adc_lines)
    d.arrow(div.left(), (465, 175))
    pid = d.box(190, 160, 120, 64, "PID", ["bucle principal", "ref. 512 en rampa"], tone=WARM)
    d.arrow(adc.left(), pid.right())
    tim = d.box(50, 160, 110, 64, "Timer1", [f"cada 10 {MU}s:", "dithering"], tone=WARM)
    d.arrow(pid.left(), tim.right())
    d.label(175, 150, "u")
    ocr = d.box(50, 250, 260, 56, "OCR1A: 160 cuentas por periodo", ["salida OC1A en PB1"])
    d.arrow(tim.bottom(), (105, 250))
    d.arrow(ocr.left(), (16, 278), (16, 60), drv.left())
    d.label(24, 100, "PB1", anchor="start", color=MUTE)
    return d.svg()
