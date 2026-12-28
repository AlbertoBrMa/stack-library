"""Capítulo 18: el impulso 8/20 de 5 kA (tipo 2) frente al 10/350 de 12,5 kA (tipo 1)."""

from figures.inst_model_protection import surge_8_20, surge_10_350
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

MU = "\N{MICRO SIGN}"

T_END_US = 600.0
SAMPLES = 1200
WAVES = ((surge_8_20, 5000.0, YEL, (30, 5.3), f"8/20 {MU}s, 5 kA: 0,087 C y 304 J/Ω"),
         (surge_10_350, 12500.0, BLUE, (200, 10.4), f"10/350 {MU}s, 12,5 kA: 6,1 C y 39 547 J/Ω"))


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 540, 260, (0, T_END_US), (0, 14))
    ax.frame(c, ticks([0, 100, 200, 300, 400, 500, 600]), ticks([0, 2, 4, 6, 8, 10, 12, 14]),
             f"tiempo ({MU}s)", "corriente (kA)")
    for wave, peak, color, (x, y), text in WAVES:
        pts = [(k * T_END_US / SAMPLES, wave(k * T_END_US / SAMPLES * 1e-6, peak) / 1000)
               for k in range(SAMPLES + 1)]
        ax.curve(c, pts, color=color, width=2.0)
        ax.label(c, x, y, text, color)
    ax.curve(c, [(350, 0), (350, 6.25)], color=INK, dashed=True)
    ax.label(c, 355, 1.0, f"350 {MU}s: la mitad de la cresta", INK)
    return c.render()
