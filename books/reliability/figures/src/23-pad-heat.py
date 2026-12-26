"""Capítulo 23: temperatura del pad según la de la punta, con el modelo de resistencias térmicas."""

import math
from functools import partial

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

K_CU = 400.0
T_CU = 35e-6
FUSION = 217.0


def r_plano(planos: int) -> float:
    return math.log(20e-3 / 0.5e-3) / (2 * math.pi * K_CU * T_CU) / planos


def t_pad(t_punta: float, r_cobre: float, r_contacto: float) -> float:
    return 25 + (t_punta - 25) * r_cobre / (r_cobre + r_contacto)


def draw() -> str:
    c = Canvas(680, 400)
    ax = Plot(70, 40, 420, 290, (250, 450), (150, 450))
    grados = [(v, f"{v} °C") for v in (250, 300, 350, 400, 450)]
    ax.frame(c, grados, ticks([150, 200, 250, 300, 350, 400, 450]),
             "temperatura de la punta", "temperatura del pad (°C)")
    ax.curve(c, [(250, FUSION), (450, FUSION)], color=MUTE, dashed=True)
    ax.label(c, 372, FUSION - 12, "fusión SAC305, 217 °C", MUTE)
    pista = 10e-3 / (K_CU * 0.25e-3 * T_CU)
    casos = [
        (pista, 10, INK, "pista fina"),
        (r_plano(1), 10, MUTE, "plano, 2 capas, punta fina"),
        (r_plano(3), 4, YEL, "3 planos, punta de pala"),
        (r_plano(3), 10, BLUE, "3 planos, punta fina"),
    ]
    for r, rc, color, _ in casos:
        ax.function(c, partial(t_pad, r_cobre=r, r_contacto=rc), color=color)
    for r, rc, color, texto in casos:
        y = ax.y(t_pad(450, r, rc))
        y += {"3 planos, punta de pala": 8, "plano, 2 capas, punta fina": -6}.get(texto, 0)
        c.text(ax.right + 6, y, texto, TextStyle(anchor="start", size=SMALL_SIZE, color=color))
    c.circle(*ax.px(350, t_pad(350, r_plano(3), 10)), 4, fill=BLUE)
    ax.note(c, 300, 172, "con la punta a 350 °C: 214 °C, no funde", color=BLUE)
    return c.render()
