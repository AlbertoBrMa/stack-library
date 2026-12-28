"""Capítulo 16: el motor de lata, visto desde arriba y en corte (escala 2 px por mm)."""

import math

from figures.mach_induction import radial_coil
from figures.style import BG, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, WARM, YEL
from figures.svg import Canvas, TextStyle

TOP = (200.0, 215.0)
MM = 2.0
CAN_R, CORE_R, RING_R = 33 * MM, 30 * MM, 142.0
NOTE = TextStyle(size=SMALL_SIZE, anchor="start")
NOTE_END = TextStyle(size=SMALL_SIZE, anchor="end")
TITLE = TextStyle(weight="600")


def top_view(c: Canvas) -> None:
    cx, cy = TOP
    c.text(cx, 30, "Vista desde arriba", TITLE)
    c.circle(cx, cy, RING_R, fill="none", stroke=MUTE)
    c.circle(cx, cy, RING_R - 5, fill="none", stroke=MUTE)
    for k, name in enumerate("abc"):
        radial_coil(c, TOP, 120 * k, CAN_R + 1 * MM + 6, 60, 30)
        a = math.radians(120 * k)
        lx, ly = cx + math.cos(a) * 112, cy - math.sin(a) * 112
        c.text(lx + 22 * math.cos(a + math.pi / 2), ly - 22 * math.sin(a + math.pi / 2), name,
               TextStyle(weight="600", color=BLUE))
    c.circle(cx, cy, CAN_R, fill=BG, stroke=INK)
    c.circle(cx, cy, CORE_R, fill=BG, stroke=MUTE)
    c.circle(cx, cy, 3, fill=INK)
    a = math.radians(60)
    x0, y0 = cx + math.cos(a) * CAN_R, cy - math.sin(a) * CAN_R
    c.line([(x0 - 5, y0 - 3), (x0 + 3, y0 + 5)], color=INK, width=5)
    sx, sy = cx + math.cos(a) * (CAN_R + 12), cy - math.sin(a) * (CAN_R + 12)
    c.rect(sx - 2, sy - 22, 22, 16, tone=WARM, radius=2)
    c.text(sx + 24, sy - 30, "sensor", NOTE)
    c.text(cx, cy + 20, "núcleo", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(cx + 95, cy + 128, "aro de fleje", NOTE)


def side_view(c: Canvas) -> None:
    x = 600.0
    c.text(x, 30, "Corte", TITLE)
    c.line([(470, 380), (730, 380)], color=INK, width=2)
    c.rect(x - 4, 240, 8, 140, tone=PLAIN, radius=1)
    c.rect(x - CORE_R, 250, 2 * CORE_R, 30, tone=PLAIN, radius=2)
    for y in range(256, 280, 6):
        c.line([(x - CORE_R, y), (x + CORE_R, y)], color=MUTE, width=0.8)
    c.line([(x, 240), (x, 203)], color=INK, width=1.2)
    c.line([(x - CAN_R, 292), (x - CAN_R, 205), (x - 20, 200), (x, 203), (x + 20, 200),
            (x + CAN_R, 205), (x + CAN_R, 292)], color=INK, width=1.8)
    c.line([(x - CAN_R, 208), (x - CAN_R, 228)], color=INK, width=5)
    c.rect(x - CAN_R - 30, 208, 22, 20, tone=WARM, radius=2)
    for side in (-1, 1):
        head = x + side * (CAN_R + 1 * MM)
        body = head + side * 6
        c.rect(min(head, head + side * 6), 252, 6, 26, tone=PLAIN, radius=1)
        c.rect(min(body, body + side * 60), 250, 60, 30, tone=PLAIN, radius=1)
        c.polygon([(body, 250), (body + side * 60, 250), (body + side * 60, 280), (body, 280)],
                  fill="none", stroke=BLUE)
    c.text(x - CAN_R - 34, 218, "sensor", NOTE_END)
    c.text(x + CAN_R + 8, 190, "lata invertida", NOTE)
    c.text(x + 10, 222, "aguja", NOTE)
    c.text(x + CAN_R + 10, 300, "bobina con", NOTE)
    c.text(x + CAN_R + 10, 316, "tornillo M8", NOTE)
    c.text(x - 10, 300, "arandelas (núcleo)", NOTE_END)
    c.text(x + 10, 350, "varilla roscada", NOTE)
    c.text(x - CAN_R - 6, 240, "cinta", TextStyle(size=SMALL_SIZE, anchor="end", color=YEL))


def draw() -> str:
    c = Canvas(760, 400)
    top_view(c)
    side_view(c)
    return c.render()
