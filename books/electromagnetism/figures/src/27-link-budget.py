"""Capítulo 27: balance del enlace LoRa (SF12, 868,3 MHz, 25 mW PRA) a 10 km en espacio libre."""

import math

from figures.em_model_constants import C0
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

FREQ = 868.3e6
DISTANCE = 10e3
ERP_MW = 25.0
G_DIPOLE = 2.15                 # dBi
SENSITIVITY = -136.0            # dBm, SX1276 con SF12 y 125 kHz
Y_RANGE = (-150.0, 30.0)
STAGE_WIDTH = 0.7               # anchura de cada escalón (en unidades del eje x)
DB_DIGITS = 1                   # decimales de los niveles en dB y dBm
NAMES = ("transmisor", "antena TX", "espacio libre", "antena RX")


def free_space_loss() -> float:
    return 20 * math.log10(4 * math.pi * DISTANCE * FREQ / C0)


def levels() -> list[float]:
    tx = 10 * math.log10(ERP_MW)
    eirp = tx + G_DIPOLE
    arriving = eirp - free_space_loss()
    return [tx, eirp, arriving, arriving + G_DIPOLE]


def steps(c: Canvas, p: Plot, values: list[float]) -> None:
    for i, value in enumerate(values):
        c.line([p.px(i, value), p.px(i + STAGE_WIDTH, value)], color=BLUE, width=2.5)
        if i:
            c.line([p.px(i - 1 + STAGE_WIDTH, values[i - 1]), p.px(i, value)], color=BLUE,
                   width=THIN, dashed=True)
        p.label(c, i + 0.12, value + 9, f"{decimal(value, DB_DIGITS)} dBm")
        c.text(p.x(i + STAGE_WIDTH / 2), p.bottom + 16, NAMES[i],
               TextStyle(size=SMALL_SIZE, color=MUTE))


def draw() -> str:
    c = Canvas(640, 375)
    p = Plot(80, 40, 520, 290, (0.0, 4.0), Y_RANGE)
    y_ticks = ticks([-150, -120, -90, -60, -30, 0, 30])
    p.frame(c, [], y_ticks, "", "nivel (dBm)")
    values = levels()
    steps(c, p, values)
    c.line([p.px(0, SENSITIVITY), p.px(4, SENSITIVITY)], color=YEL, dashed=True)
    p.note(c, 0.05, SENSITIVITY + 6, "sensibilidad del SX1276 (SF12): \N{MINUS SIGN}136 dBm",
           color=YEL)
    x_margin = 3 + STAGE_WIDTH / 2
    c.arrow([p.px(x_margin, SENSITIVITY), p.px(x_margin, values[-1])], color=INK, start=True)
    p.label(c, x_margin + 0.04, (SENSITIVITY + values[-1]) / 2 + 6,
            f"margen {decimal(values[-1] - SENSITIVITY, DB_DIGITS)} dB")
    p.label(c, 1.92, -45, f"\N{MINUS SIGN}{decimal(free_space_loss(), DB_DIGITS)} dB a 10 km", MUTE)
    return c.render()
