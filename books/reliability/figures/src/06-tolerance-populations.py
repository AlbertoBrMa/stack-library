"""Capítulo 6: tres poblaciones de resistencias que cumplen el mismo «±5 %»."""

import random

from figures.plot_axes import Plot, ticks
from figures.rel_design import bin_counts, histogram
from figures.style import ACCENT, MUTE, MUTED, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

N = 20_000
FINO, GRUESO = 0.01, 0.05
LAST = 2
BINS = 40
PANEL_H = 90
GAP = 42


def populations() -> list[tuple[str, list[float]]]:
    """Las mismas muestras que el capítulo: semilla 6, en el mismo orden."""
    azar = random.Random(6)  # noqa: S311 (muestras de la figura, con semilla fija)
    uniforme = [100 * azar.uniform(-0.05, 0.05) for _ in range(N)]
    normal = [100 * azar.gauss(0, 0.05 / 3) for _ in range(N)]
    cribada: list[float] = []
    while len(cribada) < N:
        x = azar.gauss(0, 0.02)
        if FINO < abs(x) <= GRUESO:
            cribada.append(100 * x)
    normal_name = "normal, límites en ±3σ"  # noqa: RUF001
    return [("uniforme", uniforme), (normal_name, normal), ("cribada: sin las del 1 %", cribada)]


def draw() -> str:
    c = Canvas(640, 3 * PANEL_H + 2 * GAP + 90)
    tones = [MUTED, ACCENT, WARM]
    for k, ((name, xs), tone) in enumerate(zip(populations(), tones, strict=True)):
        top = 30 + k * (PANEL_H + GAP)
        counts = bin_counts(xs, -5, 5, BINS)
        ax = Plot(80, top, 520, PANEL_H, (-5, 5), (0, 2000))
        last = k == LAST
        x_ticks = ticks(range(-5, 6), unit="%") if last else []
        ax.frame(c, x_ticks, ticks([0, 1000, 2000]), "error respecto al nominal" if last else "",
                 "", y_label_at=(0, -12))
        if last:
            c.rect(ax.x(-1), top, ax.x(1) - ax.x(-1), PANEL_H, tone=MUTED, radius=0,
                   dashed=True, width=1.0)
            ax.note(c, 0, 1750, "vendidas como 1 %", color=MUTE, anchor="middle")
        histogram(ax, c, counts, -5, 5, tone=tone)
        c.text(80, top - 12, name, TextStyle(anchor="start", size=SMALL_SIZE + 2, weight="600"))
    note = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end")
    c.text(600, 18, "piezas por clase de 0,25 %", note)
    return c.render()
