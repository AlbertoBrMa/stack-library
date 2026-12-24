"""Capítulo 1: las tres capas (espacio de usuario, kernel y hardware) y lo que las separa."""

from collections.abc import Sequence

from figures.style import ACCENT, BLUE, MUTE, PLAIN, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

WIDTH = 560
LEFT = 10
LAYER_W = WIDTH - 2 * LEFT
LAYER_H = 66
GAP = 46
ITEMS_X = 190
ARROW_X = 120


def layer(
    canvas: Canvas, y: float, name: str, ring: str, items: Sequence[str], tone: Tone,
) -> None:
    canvas.rect(LEFT, y, LAYER_W, LAYER_H, tone=tone)
    canvas.line([(ITEMS_X - 14, y + 10), (ITEMS_X - 14, y + LAYER_H - 10)], color=tone.stroke)
    mid = y + LAYER_H / 2
    name_y = mid - 9 if ring else mid
    canvas.text(LEFT + 14, name_y, name, TextStyle(anchor="start", weight="700"))
    if ring:
        ring_style = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
        canvas.text(LEFT + 14, mid + 10, ring, ring_style)
    for row, item in enumerate(items):
        line_y = mid + (row - (len(items) - 1) / 2) * 20
        canvas.text(ITEMS_X, line_y, item, TextStyle(anchor="start"))


def boundary(canvas: Canvas, y: float, label: str) -> None:
    """Flecha doble entre dos capas, con lo que las comunica a la derecha."""
    canvas.arrow([(ARROW_X, y + 4), (ARROW_X, y + GAP - 4)], color=BLUE, start=True)
    style = TextStyle(anchor="start", color=BLUE, weight="600")
    canvas.text(ARROW_X + 14, y + GAP / 2, label, style)


def draw() -> str:
    canvas = Canvas(WIDTH, 3 * LAYER_H + 2 * GAP + 20)
    y = 10.0
    user = ["tu API · PostgreSQL · bash · systemd …", "glibc · libssl · libpython …"]
    layer(canvas, y, "Espacio de usuario", "anillo 3", user, PLAIN)
    y += LAYER_H
    boundary(canvas, y, "llamadas al sistema")
    y += GAP
    kernel = ["procesos · memoria · ficheros · red", "planificador · drivers · seguridad"]
    layer(canvas, y, "Kernel", "anillo 0", kernel, ACCENT)
    y += LAYER_H
    boundary(canvas, y, "interrupciones, MMU, E/S")
    y += GAP
    hardware = ["CPU · RAM · NVMe · red · GPU · teclado"]
    layer(canvas, y, "Hardware", "", hardware, WARM)
    return canvas.render()
