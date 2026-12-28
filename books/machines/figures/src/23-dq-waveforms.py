"""Capítulo 23: de tres corrientes de fase a alfa-beta y a d-q, con un 5 % de quinto armónico."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

ALPHA = "\N{GREEK SMALL LETTER ALPHA}"
BETA = "\N{GREEK SMALL LETTER BETA}"

H5 = 0.05


def phases(theta: float) -> list[float]:
    return [2 * math.cos(theta + math.pi / 2 - 2 * math.pi * k / 3)
            + 2 * H5 * math.cos(5 * (theta - 2 * math.pi * k / 3)) for k in range(3)]


def alpha_beta(theta: float) -> tuple[float, float]:
    a, b, c = phases(theta)
    return 2 / 3 * (a - b / 2 - c / 2), (b - c) / math.sqrt(3)


def dq(theta: float) -> tuple[float, float]:
    al, be = alpha_beta(theta)
    return al * math.cos(theta) + be * math.sin(theta), -al * math.sin(theta) + be * math.cos(theta)


def draw() -> str:
    c = Canvas(640, 560)
    x_ticks = ticks(range(0, 721, 90), unit="°")
    xs = [720 * k / 720 for k in range(721)]
    colors = (INK, BLUE, YEL)
    top = Plot(70, 30, 530, 120, (0, 720), (-2.4, 2.4))
    top.frame(c, x_ticks, ticks((-2, 0, 2)), "", "ia, ib, ic (A)", tick_gap=14)
    for k in range(3):
        top.curve(c, [(x, phases(math.radians(x))[k]) for x in xs], color=colors[k])
    mid = Plot(70, 210, 530, 120, (0, 720), (-2.4, 2.4))
    mid.frame(c, x_ticks, ticks((-2, 0, 2)), "", f"i{ALPHA}, i{BETA} (A)", tick_gap=14)
    for k in range(2):
        mid.curve(c, [(x, alpha_beta(math.radians(x))[k]) for x in xs], color=colors[k])
    low = Plot(70, 390, 530, 120, (0, 720), (-0.4, 2.4))
    low.frame(c, x_ticks, ticks((0, 1, 2)), "ángulo eléctrico", "id, iq (A)")
    for k, name in enumerate(("id", "iq")):
        low.curve(c, [(x, dq(math.radians(x))[k]) for x in xs], color=colors[k])
        low.label(c, 610, 0.35 if k == 0 else 1.65, name, colors[k])
    return c.render()
