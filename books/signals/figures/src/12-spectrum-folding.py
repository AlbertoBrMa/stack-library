"""Capítulo 12: el espectro de una señal muestreada se repite alrededor de cada múltiplo de fs."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, YEL
from figures.svg import Canvas

FS = 10.0
SIGNAL = 3.0
INTERFERENCE = 9.0
TOP = 25.0


def images(f: float) -> list[float]:
    out = []
    for k in range(3):
        out += [k * FS + f, k * FS - f]
    return sorted({x for x in out if 0 < x <= TOP})


def draw() -> str:
    c = Canvas(660, 330)
    ax = Plot(60, 50, 560, 200, (0, TOP), (0, 1.4))
    ax.frame(c, ticks(range(0, 26, 5), unit="kHz"), [], "frecuencia", "")
    for x, text in ((FS / 2, "fs/2"), (FS, "fs"), (2 * FS, "2fs")):
        c.line([ax.px(x, 0), ax.px(x, 1.22)], color=MUTE, dashed=True)
        ax.note(c, x, 1.32, text, color=MUTE, anchor="middle")
    ax.stems(c, [(f, 1.0) for f in images(SIGNAL)], color=BLUE)
    ax.stems(c, [(f, 0.6) for f in images(INTERFERENCE)], color=YEL)
    ax.label(c, 3.1, 1.06, "3 kHz", BLUE)
    ax.label(c, 9.1, 0.66, "9 kHz", YEL)
    ax.label(c, 1.15, 0.45, "alias", YEL)
    ax.note(c, 2.5, 1.32, "banda útil", color=BLUE, anchor="middle")
    return c.render()
