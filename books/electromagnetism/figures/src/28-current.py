"""Capítulo 28: la corriente calculada por momentos frente a la senoidal, en λ/2 y en 0,1 λ."""

import math

from figures.em_model_radiation_mom import dipole
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

RADIUS = 0.001                      # radio del hilo, en λ
CASES = ((0.5, 40), (0.1, 20))      # (longitud en λ, segmentos)
Y_RANGE = (0.0, 1.2)
PANEL_W, PANEL_H, TOP = 230, 230, 50
LEFTS = (70, 380)
TITLES = ("L = λ/2", "L = 0,1 λ")
Y_TICKS = ticks([0, 0.25, 0.5, 0.75, 1.0], 2)


def sine(length: float, z: float) -> float:
    k = 2 * math.pi
    return math.sin(k * (length / 2 - abs(z))) / math.sin(k * length / 2)


def panel(c: Canvas, left: float, length: float, segments: int, title: str) -> None:
    half = length / 2
    p = Plot(left, TOP, PANEL_W, PANEL_H, (-half, half), Y_RANGE)
    x_ticks = ticks([-half, 0, half], 2)
    p.frame(c, x_ticks, Y_TICKS, "z / λ", "|I(z)| / |I(0)|")
    _, currents = dipole(length, RADIUS, segments)
    center = abs(currents[segments // 2])
    nodes = [(-half + length * i / segments, abs(i_n) / center) for i, i_n in enumerate(currents)]
    p.function(c, lambda z: sine(length, z), color=MUTE, dashed=True)
    p.curve(c, nodes, color=BLUE)
    p.note(c, 0, 1.13, title, anchor="middle")


def draw() -> str:
    c = Canvas(640, 350)
    for left, (length, segments), title in zip(LEFTS, CASES, TITLES, strict=True):
        panel(c, left, length, segments, title)
    p = Plot(LEFTS[0], TOP, PANEL_W, PANEL_H, (-0.25, 0.25), Y_RANGE)
    p.label(c, -0.09, 0.45, "momentos", BLUE)
    p.label(c, -0.09, 0.3, "senoidal", MUTE)
    return c.render()
