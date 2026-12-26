"""Capítulo 23: el perfil de reflujo de la placa y el de un componente lento, con los límites."""

import itertools

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

PERFIL = [(0, 25), (120, 150), (210, 200), (250, 240), (270, 240), (300, 150), (340, 70)]
PASO = 0.5
TAU = 30.0  # s: hipótesis del capítulo para un componente con mucha masa térmica


def temperatura(t: float) -> float:
    for (t0, a), (t1, b) in itertools.pairwise(PERFIL):
        if t0 <= t <= t1:
            return a + (b - a) * (t - t0) / (t1 - t0)
    return PERFIL[-1][1]


def placa() -> list[tuple[float, float]]:
    return [(k * PASO, temperatura(k * PASO)) for k in range(int(PERFIL[-1][0] / PASO) + 1)]


def componente(curva: list[tuple[float, float]]) -> list[tuple[float, float]]:
    temp, salida = curva[0][1], []
    for t, t_placa in curva:
        salida.append((t, temp))
        temp += (t_placa - temp) * PASO / TAU
    return salida


def draw() -> str:
    c = Canvas(720, 450)
    plot = Plot(left=70, top=40, width=420, height=300, x_range=(0, 340), y_range=(0, 280))
    band = (plot.y(200), plot.y(150))
    c.rect(plot.left, band[0], plot.width, band[1] - band[0], tone=Tone(BLUE_BG, BLUE_BG),
           radius=0, width=0)
    plot.frame(c, ticks(range(0, 341, 60)),
              ticks(range(0, 281, 50)), "tiempo (s)", "temperatura (°C)",
               y_label_at=(0, -14))
    note = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    for value, label, color in ((217, "217 °C: funde la SAC305", MUTE),
                                (229, "229 °C: pico mínimo de la pasta", YEL),
                                (245, "245 °C: Tc de un encapsulado grueso", INK),
                                (260, "260 °C: Tc de uno fino", INK)):
        y = plot.y(value)
        c.line([(plot.left, y), (plot.right, y)], color=color, width=THIN)
        c.text(plot.right + 6, y, label, TextStyle(size=SMALL_SIZE, color=color,
                                                     anchor="start"))
    c.text(plot.left + 8, (band[0] + band[1]) / 2, "estabilización, 150 a 200 °C", note)
    curva = placa()
    plot.curve(c, curva, color=BLUE)
    plot.curve(c, componente(curva), color=INK, dashed=True)
    ly = plot.bottom + 72
    c.line([(plot.left, ly), (plot.left + 30, ly)], color=BLUE)
    c.text(plot.left + 38, ly, "placa: pico 240 °C, 51 s sobre 217 °C", note)
    c.line([(plot.left + 300, ly), (plot.left + 330, ly)], color=INK, dashed=True)
    c.text(plot.left + 338, ly, "componente lento (τ = 30 s): pico 227 °C", note)
    return c.render()
