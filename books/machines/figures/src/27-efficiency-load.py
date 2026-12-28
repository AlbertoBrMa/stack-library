"""Capítulo 27: rendimiento del motor de referencia frente a la carga, con y sin hierro."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

V = 400 / math.sqrt(3)
R1, R2, X1, X2, XM, P_MEC = 1.4, 1.1, 2.2, 2.2, 75.0, 60.0
MAX_LOAD = 120
CLASSES = (("IE2 86,6 %", 86.6), ("IE3 88,6 %", 88.6), ("IE4 91,1 %", 91.1))


def point(s: float, rfe: float | None) -> tuple[float, float]:
    z2 = R2 / s + 1j * X2
    zm = 1j * XM if rfe is None else rfe * 1j * XM / (rfe + 1j * XM)
    i1 = V / (R1 + 1j * X1 + zm * z2 / (zm + z2))
    e = V - i1 * (R1 + 1j * X1)
    p_out = 3 * abs(e / z2) ** 2 * R2 / s * (1 - s) - P_MEC
    return p_out, 100 * p_out / (3 * (V * i1.conjugate()).real)


def curve(rfe: float | None) -> list[tuple[float, float]]:
    out = []
    s = 0.002
    while s < 0.05:  # noqa: PLR2004 - pasa del 120 % de carga, de sobra
        p, eta = point(s, rfe)
        if 0 < p <= MAX_LOAD * 40:
            out.append((100 * p / 4000, eta))
        s += 0.0005
    return out


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, (10, 150), (70, 95))
    ax.frame(c, ticks(range(25, 151, 25), unit=" %"), ticks(range(70, 96, 5), unit=" %"),
             "potencia en el eje (porcentaje de 4 kW)", "rendimiento")
    ax.curve(c, curve(None), color=MUTE, dashed=True)
    ax.curve(c, curve(1400.0), color=INK)
    for name, eta in CLASSES:
        c.line([ax.px(92, eta), ax.px(108, eta)], color=YEL, width=2.5)
        c.text(ax.x(124), ax.y(eta), name, TextStyle(size=SMALL_SIZE, color=YEL, anchor="start"))
    c.circle(*ax.px(100, 88.22), 4, fill=BLUE)
    ax.label(c, 30, 93.3, "modelo sin hierro", MUTE)
    ax.label(c, 30, 79.5, "con 98 W de hierro (hipótesis)", INK)
    ax.label(c, 52, 85.2, "88,2 % a 4 kW", BLUE)
    return c.render()
