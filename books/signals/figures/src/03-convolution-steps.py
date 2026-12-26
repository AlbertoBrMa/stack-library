"""Capítulo 3: convolución gráfica de un pulso de 200 microsegundos con el RC de referencia."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL, YEL_BG
from figures.svg import Canvas

TAU, WIDTH, T = 100.0, 200.0, 150.0  # microsegundos


def y(t: float) -> float:
    if t <= 0:
        return 0.0
    if t <= WIDTH:
        return 1 - math.exp(-t / TAU)
    return (1 - math.exp(-WIDTH / TAU)) * math.exp(-(t - WIDTH) / TAU)


def draw() -> str:
    c = Canvas(640, 560)
    xt = ticks(range(0, 601, 100), unit="\N{MICRO SIGN}s")
    top = Plot(80, 40, 520, 180, (-50, 600), (0, 1.1))
    title = "x(λ) y h(t \N{MINUS SIGN} λ)·τ, con t = 150 \N{MICRO SIGN}s"
    top.frame(c, xt, ticks([0, 0.5, 1], 1), "λ", title)
    shade = [(lam, math.exp(-(T - lam) / TAU)) for lam in range(0, int(T) + 1, 2)]
    pts = [top.px(0, 0), *[top.px(a, b) for a, b in shade], top.px(T, 0)]
    c.polygon(pts, fill=YEL_BG, stroke=YEL)
    top.curve(c, [(-50, 0), (0, 0), (0, 1), (WIDTH, 1), (WIDTH, 0), (600, 0)], color=INK)
    hinv = [(lam, math.exp(-(T - lam) / TAU)) for lam in range(-50, int(T) + 1)]
    top.curve(c, [*hinv, (T, 0), (600, 0)], color=BLUE)
    top.label(c, 210, 0.95, "x(λ): pulso de 1 V", INK)
    top.label(c, 160, 0.6, "h(t \N{MINUS SIGN} λ): invertida y desplazada", BLUE)
    top.label(c, 20, 0.2, "área = y(150 \N{MICRO SIGN}s)", YEL)

    bot = Plot(80, 330, 520, 150, (-50, 600), (0, 1.0))
    bot.frame(c, xt, ticks([0, 0.5, 1], 1), "t", "salida y(t), en voltios")
    bot.function(c, y, color=BLUE)
    c.circle(*bot.px(T, y(T)), 4, fill=YEL)
    bot.label(c, 260, 0.9, "y(150 \N{MICRO SIGN}s) = 0,777 V", YEL)
    bot.label(c, 330, 0.4, "descarga tras el pulso", MUTE)
    return c.render()
