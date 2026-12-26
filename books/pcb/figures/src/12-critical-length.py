"""Capítulo 12: longitud crítica de una pista frente al tiempo de subida del flanco."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

TPD_PS_MM = 5.95  # microstrip del apilado de referencia (εeff ≈ 3,18)
POINTS = [
    (1.0, "lógica rápida, 1 ns", INK, "start"),
    (4.0, "USB full speed (mín.), 4 ns", BLUE, "end"),
    (5.0, "ATmega328P (hipótesis), 5 ns", YEL, "start"),
    (8.0, "74HC04 a 4,5 V (típ.), 8 ns", INK, "end"),
]


def critical_cm(tr_ns: float) -> float:
    return tr_ns * 1000 / (6 * TPD_PS_MM) / 10


def draw() -> str:
    c = Canvas(640, 360)
    p = Plot(70, 40, 520, 250, (0, 10), (0, 30))
    x1, y1 = p.px(10, critical_cm(10))
    x0, y0 = p.px(0, 0)
    c.polygon([(x0, y0), (x1, y1), (x1, y0)], fill=BLUE_BG)
    p.frame(c, ticks(range(0, 11, 2)), ticks(range(0, 31, 5)),
            "tiempo de subida del flanco (ns)", "longitud (cm)", tick_gap=18, y_label_at=(-40, -16))
    p.function(c, critical_cm, color=BLUE)
    p.note(c, 0.4, 27.5, "es una línea de transmisión", color=MUTE)
    p.note(c, 6.9, 4, "se comporta como un nudo", color=BLUE)
    for tr, label, color, anchor in POINTS:
        xp, yp = p.px(tr, critical_cm(tr))
        c.circle(xp, yp, 4, fill=color)
        if anchor == "start":
            p.note(c, tr + 0.2, critical_cm(tr) - 1.2, label, color=color)
        else:
            p.note(c, tr - 0.25, critical_cm(tr) + 1.2, label, color=color, anchor="end")
    p.note(c, 10, critical_cm(10) + 1.2, "tr/6", color=BLUE, anchor="end")
    return c.render()
