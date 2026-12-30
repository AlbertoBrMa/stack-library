"""Capítulo 5: error de la derivada numérica de 1/x en x = 3 frente al paso h.

Solo usa sumas, restas, productos y divisiones, que IEEE 754 redondea igual en cualquier máquina, y
los pasos h salen de `decade_points` (en decimal, sin la libm): así el ruido de redondeo de la
figura es el mismo en todas.
"""

import sys

from figures.calc_common import decade_points
from figures.calc_labels import power_ticks
from figures.plot_axes import Plot
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

X0 = 3.0
EXACT = -1 / (X0 * X0)
EPS = sys.float_info.epsilon
SAMPLES_PER_DECADE = 8
H_EXPONENTS = (-15, -1)
FLOOR = 1e-16
PLOT_WIDTH = 504         # px: 4,5 px por octavo de década, así ningún paso cae a medio redondeo


def f(x: float) -> float:
    return 1 / x


def relative(estimate: float) -> float:
    return max(abs(estimate - EXACT) / abs(EXACT), FLOOR)


def forward(h: float) -> float:
    return relative((f(X0 + h) - f(X0)) / h)


def centered(h: float) -> float:
    return relative((f(X0 + h) - f(X0 - h)) / (2 * h))


def model_forward(h: float) -> float:
    return h / X0 + 2 * EPS / h * X0          # h·|f″|/(2|f'|) + 2ε·|f|/(h·|f'|)


def model_centered(h: float) -> float:
    return h * h / (X0 * X0) + EPS / h * X0       # h²·|f‴|/(6|f'|) + ε·|f|/(h·|f'|)


def draw() -> str:
    c = Canvas(640, 420)
    ax = Plot(90, 40, PLOT_WIDTH, 300, (1e-15, 1e-1), (1e-14, 1.0), x_log=True, y_log=True)
    ax.frame(c, power_ticks(range(-15, 0, 2)), power_ticks(range(-14, 1, 2)), "paso h",
             "error relativo de la derivada")
    hs = decade_points(*H_EXPONENTS, SAMPLES_PER_DECADE)
    for model in (model_forward, model_centered):
        ax.function(c, model, hs, color=MUTE, dashed=True)
    ax.curve(c, [(h, forward(h)) for h in hs], color=YEL)
    ax.curve(c, [(h, centered(h)) for h in hs], color=BLUE)
    ax.label(c, 3e-6, 3e-2, "hacia delante: error ∝ h", YEL)
    ax.label(c, 2e-4, 3e-10, "centrada: ∝ h²", BLUE)
    ax.label(c, 1.5e-15, 3e-2, "redondeo: ∝ ε/h", MUTE)
    ax.label(c, 1e-14, 1e-12, "discontinuas: el modelo del texto", MUTE)
    return c.render()
