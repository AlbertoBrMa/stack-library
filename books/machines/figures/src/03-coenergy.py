"""Capítulo 3: energía y coenergía en el plano λ-i y el trabajo virtual al cerrar el entrehierro."""

import math

from figures.plot_axes import Plot
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL, YEL_BG
from figures.svg import Canvas, TextStyle

I0 = 1.0


def lam(i: float, k: float) -> float:
    """Flujo concatenado con saturación; k mayor = entrehierro más pequeño."""
    return math.tanh(k * i) / 1.1


def _axes(c: Canvas, ax: Plot, title: str) -> None:
    c.line([ax.px(0, 0), ax.px(1.25, 0)], color=INK)
    c.line([ax.px(0, 0), ax.px(0, 1.0)], color=INK)
    c.text(ax.x(1.25) + 6, ax.y(0), "i", TextStyle(anchor="start"))
    c.text(ax.x(0) - 6, ax.y(1.0), "λ", TextStyle(anchor="end"))
    c.text(ax.left, ax.top - 18, title, TextStyle(anchor="start", weight="600"))


def draw() -> str:
    c = Canvas(600, 600)
    small = TextStyle(anchor="start", size=SMALL_SIZE)
    ax = Plot(60, 50, 440, 210, (0, 1.3), (0, 1.0))
    _axes(c, ax, "Energía W y coenergía W\N{PRIME} para una posición")
    xs = [I0 * k / 100 for k in range(101)]
    curve = [(i, lam(i, 1.2)) for i in xs]
    l0 = lam(I0, 1.2)
    c.polygon([ax.px(0, 0), *[ax.px(i, v) for i, v in curve], ax.px(I0, 0)], fill=BLUE_BG)
    c.polygon([ax.px(0, 0), *[ax.px(i, v) for i, v in curve], ax.px(0, l0)], fill=YEL_BG)
    ax.function(c, lambda i: lam(i, 1.2), color=INK)
    c.line([ax.px(I0, 0), ax.px(I0, l0), ax.px(0, l0)], color=MUTE, dashed=True)
    c.text(ax.x(0.68), ax.y(0.22), "W\N{PRIME} (coenergía)", TextStyle(color=BLUE))
    c.text(ax.x(0.2), ax.y(0.62), "W (energía)", TextStyle(color=YEL))
    c.text(ax.x(I0), ax.y(0) + 16, "i₀", small)
    c.text(ax.x(0) - 8, ax.y(l0), "λ₀", TextStyle(anchor="end", size=SMALL_SIZE))
    ax2 = Plot(60, 350, 440, 210, (0, 1.3), (0, 1.0))
    _axes(c, ax2, "La armadura se acerca dx con la corriente fija")
    near = [(i, lam(i, 1.5)) for i in xs]
    far = [(i, lam(i, 1.2)) for i in xs]
    c.polygon([*[ax2.px(i, v) for i, v in near], *[ax2.px(i, v) for i, v in reversed(far)]],
              fill=BLUE_BG)
    ax2.function(c, lambda i: lam(i, 1.5), color=BLUE)
    ax2.function(c, lambda i: lam(i, 1.2), color=INK)
    c.line([ax2.px(I0, 0), ax2.px(I0, lam(I0, 1.5))], color=MUTE, dashed=True)
    ax2.label(c, 1.0, 0.86, "x \N{MINUS SIGN} dx", BLUE)
    ax2.label(c, 1.02, 0.65, "x", INK)
    c.text(ax2.x(0.62), ax2.y(0.28), "dW\N{PRIME} = F·dx", TextStyle(color=BLUE))
    c.arrow([ax2.px(0.6, 0.33), ax2.px(0.45, 0.47)], color=BLUE)
    c.text(ax2.x(I0), ax2.y(0) + 16, "i₀", small)
    return c.render()
