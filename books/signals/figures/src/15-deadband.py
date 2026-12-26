"""Capítulo 15: el biquad de referencia en coma fija vuelve a cero (o no) tras un escalón."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL, YEL_BG, Tone
from figures.svg import Canvas

B = (16, 31, 15)
A1, A2 = -31313, 14991
STEP_END = 3000


def run(mode: str, steps: int = 3000) -> list[int]:
    """Escalón de 10000 durante 3000 muestras y luego cero; devuelve la salida tras el cero."""
    x1 = x2 = y1 = y2 = rest = 0
    out = []
    for n in range(STEP_END + steps):
        x = 10_000 if n < STEP_END else 0
        acc = B[0] * x + B[1] * x1 + B[2] * x2 - A1 * y1 - A2 * y2
        if mode == "redondeo":
            acc += 1 << 13
        elif mode == "resto":
            acc += rest
            rest = acc & 0x3FFF
        y = acc >> 14
        x2, x1, y2, y1 = x1, x, y1, y
        if n >= STEP_END:
            out.append(y)
    return out


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 500, 280, (0, 3000), (-150, 150))
    band = Tone(YEL_BG, YEL_BG)
    top, bottom = ax.y(132), ax.y(-132)
    c.rect(ax.left, top, ax.width, bottom - top, tone=band, radius=0, width=0)
    x_ticks = ticks(range(0, 3001, 500))
    y_ticks = ticks(range(-150, 151, 50))
    ax.frame(c, x_ticks, y_ticks, "muestras desde que la entrada vuelve a cero", "salida")
    for mode, color in (("truncar", INK), ("redondeo", YEL), ("resto", BLUE)):
        ax.curve(c, list(enumerate(run(mode))), color=color)
    ax.label(c, 2050, 125, "redondeando: se queda en 110", YEL)
    ax.label(c, 2050, -45, "truncando: se queda en \N{MINUS SIGN}22", INK)
    ax.label(c, 2050, 20, "con el resto: 0", BLUE)
    ax.label(c, 1500, -140, "zona muerta del redondeo: ±132", MUTE)
    return c.render()
