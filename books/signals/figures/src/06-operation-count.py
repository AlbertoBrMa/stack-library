"""Capítulo 6: productos complejos de la DFT directa frente a la FFT radix-2."""

from figures.plot_axes import Plot
from figures.style import BLUE, MUTE
from figures.svg import Canvas

SIZES = [2**p for p in range(1, 17)]
X_TICKS = [(2.0, "2"), (16.0, "16"), (128.0, "128"), (1024.0, "1024"), (8192.0, "8192"),
           (65536.0, "65.536")]
Y_TICKS = [(1.0, "1"), (1e2, "100"), (1e4, "10\N{SUPERSCRIPT FOUR}"),
           (1e6, "10\N{SUPERSCRIPT SIX}"), (1e8, "10\N{SUPERSCRIPT EIGHT}"),
           (1e10, "10\N{SUPERSCRIPT ONE}\N{SUPERSCRIPT ZERO}")]


def fft_products(n: int) -> float:
    return n // 2 * (n.bit_length() - 1)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 500, 290, (2, 65536), (1, 1e10), x_log=True, y_log=True)
    ax.frame(c, X_TICKS, Y_TICKS, "número de muestras N", "productos complejos", x_grid=True)
    dft = [(float(n), float(n * n)) for n in SIZES]
    fft = [(float(n), fft_products(n)) for n in SIZES]
    ax.curve(c, dft, color=MUTE)
    ax.curve(c, fft, color=BLUE)
    for x, y in dft:
        c.circle(*ax.px(x, y), 3, fill=MUTE)
    for x, y in fft:
        c.circle(*ax.px(x, y), 3, fill=BLUE)
    for point, color in ((dft[11], MUTE), (fft[11], BLUE)):
        c.circle(*ax.px(*point), 6, fill="none", stroke=color)
    ax.label(c, 6, 3e5, "DFT directa: N\N{SUPERSCRIPT TWO}", MUTE)
    ax.label(c, 200, 25, "FFT: (N/2)\N{MIDDLE DOT}log\N{SUBSCRIPT TWO} N", BLUE)
    ax.note(c, 2900, 2.2e7, "16,8 millones", color=MUTE, anchor="end")
    ax.note(c, 5200, 1.2e4, "24.576", color=BLUE, anchor="start")
    return c.render()
