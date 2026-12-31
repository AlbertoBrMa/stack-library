"""Capítulo 15: tasa de error de bits de BPSK en AWGN frente a Eb/N0, con dos puntos marcados."""

import math
from typing import Final

from figures.calc_labels import power_ticks
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, WARM
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
HEIGHT: Final = 344.0
PLOT: Final = Plot(70.0, 24.0, 500.0, 240.0, (0.0, 12.0), (1e-6, 1.0), y_log=True)
MARKS: Final = ((4.0, "BER 1,25·10⁻²"), (9.6, "BER 1·10⁻⁵"))


def ber(ebn0_db: float) -> float:
    """BER de BPSK: Q(√(2·Eb/N0)), con Q(x) = ½·erfc(x/√2)."""
    gamma = 10 ** (ebn0_db / 10)
    return 0.5 * math.erfc(math.sqrt(2 * gamma) / math.sqrt(2))


def draw() -> str:
    c = Canvas(WIDTH, HEIGHT)
    PLOT.frame(
        c,
        ticks((0, 2, 4, 6, 8, 10, 12), 0, "dB"),
        power_ticks(range(-6, 1)),
        "Eb/N0 (dB)",
        "tasa de error de bits",
    )
    PLOT.function(c, ber, steps=240, color=BLUE)
    for x, text in MARKS:
        px, py = PLOT.px(x, ber(x))
        c.circle(px, py, 4, fill=WARM.stroke)
        PLOT.label(c, x, ber(x), text, WARM.stroke)
    c.line([PLOT.px(0, 1e-5), PLOT.px(12, 1e-5)], color=MUTE, dashed=True, width=1.0)
    c.text(
        WIDTH / 2,
        HEIGHT - 8,
        "curva de BPSK en AWGN; la pendiente crece con Eb/N0",
        TextStyle(size=12, color=MUTE),
    )
    return c.render()
