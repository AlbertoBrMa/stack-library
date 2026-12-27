"""Capítulo 24: productos de una cifra, método del colegio frente a Karatsuba (contados)."""

from figures.plot_axes import Plot
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

SIZES = [16, 64, 256, 1024]
KARATSUBA = [137, 1220, 11086, 99430]   # recuentos del capítulo, con random.Random(7)
X_TICKS = [(n, str(n)) for n in SIZES]
Y_TICKS = [(10.0**e, f"{10**e:,}".replace(",", " ")) for e in range(2, 7)]


def draw() -> str:
    c = Canvas(600, 380)
    ax = Plot(110, 40, 440, 260, (12, 1400), (60, 2e6), x_log=True, y_log=True)
    ax.frame(c, X_TICKS, Y_TICKS, "cifras de cada factor (n)", "productos de una cifra",
             x_grid=True)
    ax.function(c, lambda n: n * n, [12, 1400], color=YEL)
    ax.curve(c, list(zip(SIZES, KARATSUBA, strict=True)), color=BLUE)
    for n, k in zip(SIZES, KARATSUBA, strict=True):
        c.circle(*ax.px(n, k), 4, fill=BLUE)
        c.circle(*ax.px(n, n * n), 4, fill=YEL)
    ax.label(c, 14, 1.0e6, "colegio: n²", YEL)
    ax.label(c, 14, 3.5e5, "Karatsuba: ≈ n^1,585", BLUE)
    ax.note(c, 1024, 99430 / 2.4, "99 430", color=BLUE, anchor="middle")
    ax.note(c, 900, 1048576 * 1.25, "1 048 576", color=INK, anchor="end")
    return c.render()
