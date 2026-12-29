"""Capítulo 5: líneas de campo de un dipolo y de dos cargas positivas iguales."""

import math
from dataclasses import replace
from typing import Final

from figures.em_electro import MINUS, Seeds, Tracing, draw_seeded, either, near, outside
from figures.em_fields import Vec, VectorField, charge
from figures.em_model_electro import Charge, point_field
from figures.plot_axes import Plot
from figures.style import BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

WIDTH: Final = 600.0
PANEL_H: Final = 300.0
TITLE_H: Final = 26.0
SPAN_X: Final = (-3.0, 3.0)
SPAN_Y: Final = (-1.5, 1.5)
Q: Final = 1e-9                   # la escala no importa: solo se dibuja la dirección
D: Final = 1.0                    # semiseparación de las cargas, en unidades de la figura
LINES: Final = 16
SEED_R: Final = 0.1
STOP_R: Final = 0.08
TRACING: Final = Tracing(step=0.02, steps=700, color=BLUE)


def incoming(c: Canvas, plot: Plot, field: VectorField, seeds: Seeds, positives: list[Vec]) -> None:
    """Líneas que llegan a una negativa desde fuera (las demás ya salieron de la positiva)."""
    back = replace(TRACING, step=-TRACING.step)
    arrived = near(positives, 2 * STOP_R)
    draw_seeded(c, plot, field, seeds, back, either(outside(plot), near(positives, STOP_R)),
                keep=lambda line: not arrived(*line[-1]))


def panel(c: Canvas, top: float, title: str, charges: list[Charge]) -> None:
    c.text(WIDTH / 2, top + TITLE_H / 2, title, TextStyle(size=SMALL_SIZE, color=MUTE))
    plot = Plot(0, top + TITLE_H, WIDTH, PANEL_H, SPAN_X, SPAN_Y)
    field = point_field(charges)
    negatives = [(ch.x, ch.y) for ch in charges if ch.q < 0]
    positives = [(ch.x, ch.y) for ch in charges if ch.q > 0]
    stop = either(outside(plot), near(negatives, STOP_R))
    for ch in charges:
        seeds = Seeds(ch.x, ch.y, SEED_R, LINES, phase=math.pi / LINES)
        if ch.q > 0:
            draw_seeded(c, plot, field, seeds, TRACING, stop)
        else:
            incoming(c, plot, field, seeds, positives)
    for ch in charges:
        charge(c, plot, ch.x, ch.y, ch.q > 0)


def draw() -> str:
    height = 2 * (TITLE_H + PANEL_H)
    c = Canvas(WIDTH, height)
    panel(c, 0, f"dipolo: +q y {MINUS}q", [Charge(Q, -D, 0), Charge(-Q, D, 0)])
    panel(c, TITLE_H + PANEL_H, "dos cargas iguales: +q y +q", [Charge(Q, -D, 0), Charge(Q, D, 0)])
    return c.render()
