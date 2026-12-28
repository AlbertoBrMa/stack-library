"""Capítulo 18: rotores de cuatro polos con imanes superficiales y con imanes interiores en V."""

import math

from figures.style import BG, BLUE, BLUE_BG, INK, MUTE, YEL_BG
from figures.svg import Canvas, TextStyle

R_STATOR, R_GAP, R_ROTOR = 130, 100, 94


def polar(cx: float, cy: float, r: float, deg: float) -> tuple[float, float]:
    t = math.radians(deg)
    return cx + r * math.cos(t), cy - r * math.sin(t)


def frame(c: Canvas, cx: float, cy: float, title: str) -> None:
    c.circle(cx, cy, R_STATOR, fill=BG, stroke=INK)
    c.circle(cx, cy, R_GAP, fill=BG, stroke=INK)
    c.text(cx, cy - R_STATOR - 16, title)


def axes(c: Canvas, cx: float, cy: float) -> None:
    for deg, name in ((90, "d"), (45, "q")):
        end = polar(cx, cy, R_GAP + 8, deg)
        c.line([(cx, cy), end], color=BLUE, dashed=True)
        lx, ly = polar(cx, cy, R_GAP + 18, deg)
        c.text(lx, ly, name, TextStyle(color=BLUE, weight="700"))


def arc_magnet(c: Canvas, cx: float, cy: float, mid: float, fill: str, name: str) -> None:
    half = 36
    outer = [polar(cx, cy, R_ROTOR, mid + a) for a in range(-half, half + 1, 4)]
    inner = [polar(cx, cy, R_ROTOR - 16, mid - a) for a in range(-half, half + 1, 4)]
    c.polygon(outer + inner, fill=fill, stroke=INK)
    c.text(*polar(cx, cy, R_ROTOR - 8, mid), name, TextStyle(size=12))


def surface(c: Canvas, cx: float, cy: float) -> None:
    frame(c, cx, cy, "imanes superficiales (SPM)")
    c.circle(cx, cy, R_ROTOR - 16, fill=BG, stroke=INK)
    for k, mid in enumerate((90, 180, 270, 0)):
        arc_magnet(c, cx, cy, mid, BLUE_BG if k % 2 == 0 else YEL_BG, "NS"[k % 2])
    axes(c, cx, cy)


def v_magnet(c: Canvas, cx: float, cy: float, mid: float, fill: str, name: str) -> None:
    for side in (-1, 1):
        a = polar(cx, cy, 40, mid + side * 10)
        b = polar(cx, cy, 86, mid + side * 28)
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        ox, oy = -dy / n * 4, dx / n * 4
        c.polygon([(a[0] + ox, a[1] + oy), (b[0] + ox, b[1] + oy),
                   (b[0] - ox, b[1] - oy), (a[0] - ox, a[1] - oy)], fill=fill, stroke=INK)
    c.text(*polar(cx, cy, 70, mid), name, TextStyle(size=12))


def interior(c: Canvas, cx: float, cy: float) -> None:
    frame(c, cx, cy, "imanes interiores (IPM)")
    c.circle(cx, cy, R_ROTOR, fill=BG, stroke=INK)
    for k, mid in enumerate((90, 180, 270, 0)):
        v_magnet(c, cx, cy, mid, BLUE_BG if k % 2 == 0 else YEL_BG, "NS"[k % 2])
    axes(c, cx, cy)


def draw() -> str:
    c = Canvas(640, 340)
    surface(c, 165, 190)
    interior(c, 475, 190)
    for cx in (165, 475):
        c.circle(cx, 190, 10, fill=MUTE)
    return c.render()
