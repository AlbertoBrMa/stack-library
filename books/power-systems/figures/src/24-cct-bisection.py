"""Capítulo 24: la bisección del tiempo crítico, iteración a iteración."""

from figures.grid_model_nine import nine_bus_stable
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

STEPS = 12


def bisection() -> tuple[list[tuple[float, bool]], float]:
    lo, hi, tried = 0.0, 0.5, []
    for _ in range(STEPS):
        mid = (lo + hi) / 2
        ok = nine_bus_stable(mid)
        tried.append((mid * 1000, ok))
        lo, hi = (mid, hi) if ok else (lo, mid)
    return tried, lo * 1000


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 270, (0.5, STEPS + 0.5), (100, 260))
    ax.frame(c, ticks(range(1, STEPS + 1)), ticks([100, 140, 180, 220, 260], unit=" ms"),
             "iteración", "tiempo de despeje probado")
    tried, final = bisection()
    c.line([ax.px(0.5, final), ax.px(STEPS + 0.5, final)], color=MUTE, dashed=True)
    ax.label(c, 6.2, final - 12, f"tiempo crítico: {decimal(final, 1)} ms", MUTE)
    c.line([ax.px(k + 1, t) for k, (t, _) in enumerate(tried)], color=MUTE)
    for k, (t, ok) in enumerate(tried):
        c.circle(*ax.px(k + 1, t), 5, fill=BLUE if ok else YEL)
    ax.label(c, 2.3, 245, "inestable: baja el límite superior", YEL)
    ax.label(c, 2.3, 112, "estable: sube el límite inferior", BLUE)
    return c.render()
