"""Capítulo 22: reflectancia s y p de un vidrio, desde fuera y desde dentro."""

import math
from functools import partial

from figures.em_model_waves import N_GLASS, fresnel
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, MUTED, YEL
from figures.svg import Canvas

PANEL_H = 170.0
GAP = 70.0
GRAZING_DEG = 89.999         # a 90° exactos el seno de Snell da justo 1


def reflectance(n1: float, n2: float, k: int, deg: float) -> float:
    return abs(fresnel(n1, n2, math.radians(min(deg, GRAZING_DEG)))[k]) ** 2


def panel(c: Canvas, top: float, n1: float, n2: float, title: str) -> Plot:
    p = Plot(70, top, 520, PANEL_H, (0, 90), (0, 1))
    critical = math.degrees(math.asin(n2 / n1)) if n1 > n2 else None
    if critical is not None:
        c.rect(p.x(critical), p.top, p.right - p.x(critical), p.height, tone=MUTED, radius=0)
        p.note(c, critical + 3, 0.5, "reflexión total", color=MUTE)
    p.frame(c, ticks(range(0, 91, 15), unit="°"), ticks([0, 0.25, 0.5, 0.75, 1.0], 2),
            "ángulo de incidencia", "reflectancia", x_grid=True, tick_gap=16,
            y_label_at=(-50, -14))
    for k, color in ((0, BLUE), (1, YEL)):
        p.function(c, partial(reflectance, n1, n2, k), color=color, steps=900)
    brewster = math.degrees(math.atan(n2 / n1))
    c.line([(p.x(brewster), p.top), (p.x(brewster), p.bottom)], color=YEL, dashed=True)
    p.note(c, brewster + 1, 0.9, f"Brewster, {decimal(brewster, 1)}°", color=YEL)
    p.note(c, 2, 0.9, title, color=MUTE)
    return p


def draw() -> str:
    c = Canvas(640, 2 * PANEL_H + GAP + 90)
    top = panel(c, 40, 1.0, N_GLASS, "del aire al vidrio")
    top.label(c, 70, 0.5, "s", color=BLUE)
    top.label(c, 84, 0.1, "p", color=YEL)
    bottom = panel(c, 40 + PANEL_H + GAP, N_GLASS, 1.0, "del vidrio al aire")
    bottom.label(c, 20, 0.16, "s", color=BLUE)
    bottom.label(c, 34, 0.07, "p", color=YEL)
    return c.render()
