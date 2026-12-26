"""Piezas de las figuras de señales discretas: muestras, retenedor, plano z y respuesta de un H(z).

Las gráficas se dibujan sobre un `plot_axes.Plot`; el plano z, sobre un `svg.Canvas` con su
propio centro y radio en píxeles. `freq_response` evalúa un H(z) en la circunferencia unidad para
las curvas de módulo y fase.
"""

import cmath
import math
from collections.abc import Sequence

from figures.plot_axes import Plot
from figures.sig_marks import axis_line, pole_mark, zero_mark
from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

type Samples = Sequence[tuple[float, float]]


def signed_stems(ax: Plot, c: Canvas, points: Samples, *, color: str = INK) -> None:
    """Muestras: una línea desde y = 0 (no desde el suelo) hasta cada valor, con su punto."""
    for x, y in points:
        c.line([ax.px(x, 0), ax.px(x, y)], color=color)
        c.circle(*ax.px(x, y), 2.5, fill=color)


def hold(ax: Plot, c: Canvas, points: Samples, step: float, *, color: str = BLUE) -> None:
    """Retenedor de orden cero: cada valor se mantiene `step` hasta la muestra siguiente."""
    path: list[tuple[float, float]] = []
    for x, y in points:
        path += [(x, y), (x + step, y)]
    if path:
        ax.curve(c, path, color=color)


def polyval(coefs: Sequence[float], zinv: complex) -> complex:
    """c0 + c1·z⁻¹ + c2·z⁻² + … evaluado con el método de Horner."""
    acc = 0j
    for coef in reversed(coefs):
        acc = acc * zinv + coef
    return acc


def freq_response(b: Sequence[float], a: Sequence[float], f: float, fs: float) -> complex:
    """H(e^{jΩ}) de un filtro con numerador b y denominador a (en potencias de z⁻¹) a f hercios."""
    zinv = cmath.exp(-2j * math.pi * f / fs)
    return polyval(b, zinv) / polyval(a, zinv)


def zplane(
    c: Canvas,
    center: tuple[float, float],
    radius: float,
    poles: Sequence[complex],
    zeros: Sequence[complex] = (),
    *,
    extent: float = 1.3,
) -> None:
    """Plano z: ejes, circunferencia unidad, polos (aspas azules) y ceros (círculos).

    `radius` son los píxeles que mide el radio 1; los ejes llegan a ±`extent`.
    """
    cx, cy = center
    reach = radius * extent
    axis_line(c, (cx - reach, cy), (cx + reach, cy))
    axis_line(c, (cx, cy - reach), (cx, cy + reach))
    c.circle(cx, cy, radius, fill="none", stroke=MUTE)
    style = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
    c.text(cx + reach - 22, cy - 12, "Re", style)
    c.text(cx + 6, cy - reach + 6, "Im", style)
    c.text(cx + radius + 4, cy + 12, "1", style)
    for z in zeros:
        zero_mark(c, (cx + z.real * radius, cy - z.imag * radius))
    for p in poles:
        pole_mark(c, (cx + p.real * radius, cy - p.imag * radius), color=BLUE)


__all__ = ["Samples", "freq_response", "hold", "polyval", "signed_stems", "zplane"]
