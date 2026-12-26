"""Capítulo 17: el arranque normal y el hipo con demasiada capacidad en la salida."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, YEL
from figures.svg import Canvas

DT = 5e-6
T_END = 60e-3


def start(c: float, r: float, i_lim: float = 1.5, t_ss: float = 2e-3, t_fault: float = 1e-3,
          t_wait: float = 20e-3) -> list[tuple[float, float]]:
    """Tensión de salida (ms, V) del modelo de hipo del capítulo."""
    v, t, t_start, t_lim = 0.0, 0.0, 0.0, 0.0
    points = []
    while t < T_END:
        i = 0.0
        if t >= t_start:
            ref = 5.0 * min(1.0, (t - t_start) / t_ss)
            i = min(max(v / r + c * (ref - v) / DT, 0.0), i_lim)
            t_lim = t_lim + DT if i == i_lim else 0.0
            if t_lim > t_fault:
                t_start, t_lim = t + t_wait, 0.0
        v = max(v + (i - v / r) * DT / c, 0.0)
        t += DT
        points.append((t * 1e3, v))
    return points


def draw() -> str:
    c = Canvas(660, 330)
    ax = Plot(70, 40, 560, 220, (0, 60), (0, 6))
    xs = ticks([0, 10, 20, 30, 40, 50, 60], unit="ms")
    ax.frame(c, xs, ticks([0, 1, 2, 3, 4, 5, 6], unit="V"), "tiempo", "tensión de salida",
             x_grid=True)
    ax.curve(c, start(100e-6, 5.0), color=BLUE)
    ax.curve(c, start(470e-6, 5.0), color=YEL)
    ax.label(c, 8, 5.4, "100 \N{MICRO SIGN}F: arranca en 2 ms", BLUE)
    ax.label(c, 26, 4.3, "470 \N{MICRO SIGN}F: un intento cada 21 ms", YEL)
    return c.render()
