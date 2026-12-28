"""Capítulo 15: corriente presunta y corriente limitada por el automático de juguete."""

from figures.inst_model_protection import ArcBreaker, Fault, fault_current, let_through
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE
from figures.svg import Canvas

STRIDE = 20       # una de cada 20 muestras (paso de 1 us) basta para dibujar


def draw() -> str:
    fault, breaker = Fault(), ArcBreaker()
    prospective = fault_current(fault, None)
    limited = fault_current(fault, breaker)
    c = Canvas(640, 380)
    ax = Plot(70, 40, 540, 270, (0, 10), (-7, 7))
    ax.frame(c, ticks([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]), ticks([-6, -4, -2, 0, 2, 4, 6]),
             "tiempo (ms)", "corriente (kA)")
    for wave, color, dashed in ((prospective, MUTE, True), (limited, BLUE, False)):
        ax.curve(c, [(t * 1000, i / 1000) for t, i in wave[::STRIDE]], color=color,
                 dashed=dashed)
    peak_p = max(abs(i) for _, i in prospective) / 1000
    peak_l = max(abs(i) for _, i in limited) / 1000
    ax.label(c, 1.3, -4.8, f"presunta (discontinua): cresta {decimal(peak_p, 1)} kA, "
             f"I²t {decimal(let_through(prospective) / 1000, 0)} kA²s", MUTE)
    ax.label(c, 2.9, 3.2, f"con el automático: cresta {decimal(peak_l, 1)} kA, "
             f"I²t {decimal(let_through(limited) / 1000, 1)} kA²s", BLUE)
    ax.label(c, 1.05, -1.9, "se separan los contactos (1 ms)", MUTE)
    c.line([ax.px(1, -1.6), ax.px(1, 0)], color=MUTE, width=1.0, dashed=True)
    return c.render()
