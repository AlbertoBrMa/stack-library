"""Capítulo 5: copias por elemento según la política de crecimiento del array dinámico."""

from collections.abc import Callable

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

N = 1000
Y_MAX = 10.0


def cpython(nueva: int, actual: int, reservada: int) -> int:
    """La regla de list_resize al crecer (Objects/listobject.c, 3.14 y 3.15)."""
    if nueva <= reservada:
        return reservada
    propuesta = (nueva + (nueva >> 3) + 6) & ~3
    if nueva - actual > propuesta - nueva:
        propuesta = (nueva + 3) & ~3
    return propuesta


def per_element(grow: Callable[[int], int]) -> list[tuple[float, float]]:
    """(n, copias acumuladas / n) tras cada append, con la política `grow`."""
    capacity = copies = 0
    points = []
    for n in range(1, N + 1):
        if n - 1 == capacity:
            copies += n - 1
            capacity = grow(capacity)
        points.append((float(n), copies / n))
    return points


def cut(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Hasta el primer punto que se sale por arriba (la curva no vuelve)."""
    inside = [p for p in points if p[1] <= Y_MAX]
    last = len(inside)
    return points[: last + 1]


def draw() -> str:
    c = Canvas(620, 360)
    ax = Plot(70, 40, 500, 250, (0, N), (0, Y_MAX))
    ax.frame(c, ticks([0, 200, 400, 600, 800, 1000]), ticks([0, 2, 4, 6, 8, 10]),
             "número de append (n)", "copias por elemento")
    ax.curve(c, cut(per_element(lambda cap: cap + 16)), color=MUTE, dashed=True)
    ax.curve(c, per_element(lambda cap: cpython(cap + 1, cap, cap)), color=INK)
    ax.curve(c, per_element(lambda cap: max(cap + 1, int(cap * 1.5))), color=YEL)
    ax.curve(c, per_element(lambda cap: max(1, 2 * cap)), color=BLUE)
    ax.label(c, 330, 9.3, "+16 cada vez", color=MUTE)
    ax.label(c, 700, 8.6, "CPython (\N{ALMOST EQUAL TO} \N{MULTIPLICATION SIGN}1,125)", color=INK)
    ax.label(c, 700, 3.6, "\N{MULTIPLICATION SIGN}1,5", color=YEL)
    ax.label(c, 700, 0.55, "\N{MULTIPLICATION SIGN}2", color=BLUE)
    return c.render()
