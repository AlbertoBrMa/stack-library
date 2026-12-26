"""Capítulo 3: la salida como suma de respuestas al impulso retrasadas y escaladas."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

X = [1.0, 0.5, 0.8]
N = 10
COLORS = [BLUE, YEL, MUTE]


def h(n: int) -> float:
    return 0.5 * 0.5**n if n >= 0 else 0.0


def draw() -> str:
    c = Canvas(640, 560)
    ns = ticks(range(N))
    top = Plot(80, 40, 520, 100, (-0.5, N - 0.5), (0, 1.0))
    top.frame(c, ns, ticks([0, 0.5, 1], 1), "", "entrada x[n]")
    top.stems(c, [(k, v) for k, v in enumerate(X)])

    mid = Plot(80, 210, 520, 100, (-0.5, N - 0.5), (0, 0.5))
    mid.frame(c, ns, ticks([0, 0.25, 0.5], 2), "", "x[k]·h[n \N{MINUS SIGN} k] para k = 0, 1, 2")
    for k, (xk, color) in enumerate(zip(X, COLORS, strict=True)):
        pts = [(n + (k - 1) * 0.18, xk * h(n - k)) for n in range(k, N)]
        mid.stems(c, pts, color=color)
    mid.label(c, 0.2, 0.47, "x[0]·h[n]", BLUE)
    mid.label(c, 5.3, 0.3, "x[1]·h[n \N{MINUS SIGN} 1]", YEL)
    mid.label(c, 5.3, 0.2, "x[2]·h[n \N{MINUS SIGN} 2]", MUTE)

    bot = Plot(80, 380, 520, 100, (-0.5, N - 0.5), (0, 0.75))
    bot.frame(c, ns, ticks([0, 0.25, 0.5, 0.75], 2), "muestra n", "salida y[n] (la suma)")
    y = [sum(xk * h(n - k) for k, xk in enumerate(X)) for n in range(N)]
    bot.stems(c, list(enumerate(y)), color=INK)
    return c.render()
