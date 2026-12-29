"""Capítulo 9: error en el centro de la caja de 32 intervalos con Jacobi, Gauss-Seidel y SOR."""

from figures.em_model_laplace import Method, center_errors
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

INTERVALS = 32
SWEEPS = 1600
FLOOR = 1e-8                  # el suelo de la gráfica: SOR llega a cero exacto
PLOT = Plot(80, 40, 440, 260, (0, SWEEPS), (FLOOR, 1.0), y_log=True)
SUPERSCRIPT = str.maketrans("-0123456789", "\N{SUPERSCRIPT MINUS}⁰¹²³⁴⁵⁶⁷⁸⁹")
STYLES = {Method.JACOBI: MUTE, Method.GAUSS_SEIDEL: INK, Method.SOR: BLUE}
LABELS = {
    Method.JACOBI: (1000, 2e-3, "Jacobi"),
    Method.GAUSS_SEIDEL: (760, 2.5e-5, "Gauss-Seidel"),
    Method.SOR: (110, 3e-8, "SOR, ω = 1,82"),
}


def power(exp: int) -> str:
    return "1" if exp == 0 else f"10{str(exp).translate(SUPERSCRIPT)}"


def draw() -> str:
    c = Canvas(560, 360)
    y_ticks = [(10.0**exp, power(exp)) for exp in range(-8, 1, 2)]
    PLOT.frame(c, ticks(range(0, SWEEPS + 1, 400)), y_ticks, "pasadas",
               "error en el centro (V)", x_grid=True)
    for method, color in STYLES.items():
        errors = center_errors(INTERVALS, method, SWEEPS)
        end = next((k for k, e in enumerate(errors) if e < FLOOR), len(errors) - 1)
        PLOT.curve(c, list(enumerate(errors[: end + 1])), color=color)
        x, y, text = LABELS[method]
        PLOT.label(c, x, y, text, color=color)
    return c.render()
