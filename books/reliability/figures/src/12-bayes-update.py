"""Capítulo 12: probabilidades de cada causa antes y después de medir 5 V en el conector."""

from figures.plot_axes import Plot, ticks
from figures.style import BG, BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

CAUSES = ["cable", "PTC", "regulador", "soldadura", "micro"]
SERIES = [
    ("a priori", [0.40, 0.10, 0.20, 0.15, 0.15], BG, INK),
    ("hay 5 V", [0.037, 0.177, 0.353, 0.167, 0.265], BLUE_BG, BLUE),
    ("no hay 5 V", [0.822, 0.011, 0.022, 0.13, 0.016], YEL_BG, YEL),
]
BAR = 22.0


def draw() -> str:
    c = Canvas(620, 330)
    p = Plot(60, 40, 540, 220, (0, 5), (0, 1))
    p.frame(c, [], ticks([0, 0.2, 0.4, 0.6, 0.8, 1.0], 1), "", "probabilidad")
    for k, cause in enumerate(CAUSES):
        center = p.x(k + 0.5)
        for s, (_, values, fill, stroke) in enumerate(SERIES):
            x = center + (s - 1.5) * BAR
            top = p.y(values[k])
            c.rect(x, top, BAR, p.bottom - top, tone=Tone(fill, stroke), radius=0)
        c.text(center, p.bottom + 16, cause, TextStyle(size=SMALL_SIZE, color=MUTE))
    lx = 70.0
    for name, _, fill, stroke in SERIES:
        c.rect(lx, 300, 16, 12, tone=Tone(fill, stroke), radius=0)
        c.text(lx + 22, 306, name, TextStyle(size=SMALL_SIZE, anchor="start"))
        lx += 150
    return c.render()
