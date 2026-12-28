"""Capítulo 25: tensión del punto de conexión frente a la potencia de un GFL con cos φ = 1."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

P_MAX = 1.6         # p.u.: borde derecho de la gráfica
V_MIN = 0.4         # p.u.: borde de abajo
DASHED_BELOW = 3.5  # solo se dibuja la rama inestable de las redes débiles
CASES = ((10.0, INK, (1.2, 1.045)), (5.0, INK, (1.3, 0.89)), (3.0, BLUE, (1.12, 0.8)),
         (2.0, YEL, (0.62, 0.86)), (1.5, MUTE, (0.12, 0.78)))


def branch(scr: float, upper: bool, steps: int = 200) -> list[tuple[float, float]]:
    """Rama alta o baja de V(P): V⁴ - V² + (P/SCR)² = 0, hasta la punta P = SCR/2."""
    pmax = scr / 2
    out = []
    for k in range(steps + 1):
        p = pmax * k / steps
        disc = max(0.0, 1 - 4 * (p / scr) ** 2)
        v2 = (1 + math.sqrt(disc)) / 2 if upper else (1 - math.sqrt(disc)) / 2
        if p <= P_MAX:
            out.append((p, math.sqrt(v2)))
    return out


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(90, 40, 500, 290, (0.0, P_MAX), (V_MIN, 1.08))
    ax.frame(c, ticks([0.0, 0.4, 0.8, 1.2, 1.6], 1), ticks([0.4, 0.6, 0.8, 1.0], 1),
             "potencia inyectada P (p.u. del inversor)", "tensión en el punto de conexión (p.u.)")
    c.line([ax.px(1.0, 0.4), ax.px(1.0, 1.08)], color=MUTE, dashed=True)
    ax.note(c, 1.02, 0.43, "potencia nominal", color=MUTE)
    for scr, color, (lx, ly) in CASES:
        ax.curve(c, branch(scr, True), color=color)
        if scr < DASHED_BELOW:
            lower = [pt for pt in branch(scr, False) if pt[1] >= V_MIN]
            ax.curve(c, lower, color=color, dashed=True)
        ax.label(c, lx, ly, f"SCR = {scr:g}".replace(".", ","), color)
    ax.note(c, 0.02, 0.66, "punta de cada curva: P = SCR/2", color=MUTE)
    return c.render()
