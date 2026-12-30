"""Capítulo 9: el error del divisor de referencia con tolerancias uniformes y normales."""

import math
from typing import Final

from figures.calc_func import title
from figures.plot_axes import Plot, decimal, spaced, ticks
from figures.prob_limit_model import (
    NORMAL_SIGMA,
    TOLERANCE,
    UNIFORM_SIGMA,
    VIN,
    divider_errors,
)
from figures.prob_plot import density_histogram, normal_pdf, vline
from figures.style import ACCENT, INK, MUTE, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

N: Final = 100_000
SEED: Final = 2026
MV: Final = 1000.0
LO, HI, BINS = -32.0, 32.0, 64
Y_TOP: Final = 0.075
SENSITIVITY: Final = VIN / 4 * MV            # mV de salida por unidad de error relativo
WORST: Final = 2 * SENSITIVITY * TOLERANCE   # R₁ al -1 % y R₂ al +1 %, linealizado: 25 mV
X_TICKS: Final = ticks([-30, -20, -10, 0, 10, 20, 30])
Y_TICKS: Final = ticks([0, 0.025, 0.05, 0.075], 3)
PLURALS: Final = {"uniforme": "uniformes", "normal": "normales"}
KEY: Final = TextStyle(anchor="start", size=SMALL_SIZE)


def triangle(x: float) -> float:
    """Densidad de la suma de dos uniformes de semiancho WORST/2 (en mV)."""
    return max(0.0, (WORST - abs(x)) / WORST**2)


def panel(c: Canvas, top: float, kind: str, sigma_r: float, last: bool) -> None:
    ax = Plot(80, top, 520, 170, (LO, HI), (0, Y_TOP))
    ax.frame(c, X_TICKS if last else [], Y_TICKS, "error de salida (mV)" if last else "", "")
    errors = [MV * e for e in divider_errors(kind, N, SEED)]
    tone = ACCENT if kind == "uniforme" else WARM
    density_histogram(ax, c, errors, BINS, count_outside=True, tone=tone)
    sigma = math.sqrt(2) * SENSITIVITY * sigma_r
    model = triangle if kind == "uniforme" else (lambda x: normal_pdf(x, 0.0, sigma))
    ax.function(c, model, spaced(LO, HI, 640), color=INK)
    for x in (-WORST, WORST):
        vline(ax, c, x, width=1.5)
    for x in (-3 * sigma, 3 * sigma):
        vline(ax, c, x, color=MUTE, dashed=True)
    title(c, 80, top - 18, f"tolerancias {PLURALS[kind]}: σ = {sigma:.1f} mV".replace(".", ","))  # noqa: RUF001


def draw() -> str:
    c = Canvas(640, 500)
    panel(c, 40, "uniforme", UNIFORM_SIGMA, last=False)
    panel(c, 260, "normal", NORMAL_SIGMA, last=True)
    c.line([(400, 22), (420, 22)], color=INK, width=1.5)
    c.text(425, 22, f"peor caso, ±{decimal(round(WORST, 1))} mV", KEY)
    c.line([(400, 242), (420, 242)], color=MUTE, dashed=True)
    c.text(425, 242, "±3σ de la cuadratura", KEY)  # noqa: RUF001
    return c.render()
