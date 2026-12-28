"""Capítulo 4: carga en estrella (con neutro) y carga en triángulo."""

import math

from figures.style import BLUE, INK, MUTE, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, Point, TextStyle

BOX_L, BOX_W = 46.0, 18.0


def _z(c: Canvas, p1: Point, p2: Point, warm: bool = False) -> None:
    """Impedancia entre dos puntos: cable con una caja alineada en el centro."""
    (x1, y1), (x2, y2) = p1, p2
    d = math.dist(p1, p2)
    ux, uy = (x2 - x1) / d, (y2 - y1) / d
    vx, vy = -uy * BOX_W / 2, ux * BOX_W / 2
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    a = (mx - ux * BOX_L / 2, my - uy * BOX_L / 2)
    b = (mx + ux * BOX_L / 2, my + uy * BOX_L / 2)
    c.line([p1, a])
    c.line([b, p2])
    tone = WARM if warm else PLAIN
    c.polygon([(a[0] + vx, a[1] + vy), (b[0] + vx, b[1] + vy), (b[0] - vx, b[1] - vy),
               (a[0] - vx, a[1] - vy)], fill=tone.fill, stroke=tone.stroke)
    c.text(mx, my, "Z", TextStyle(size=SMALL_SIZE))


def _lines(c: Canvas, x0: float, x1: float, ys: list[float], names: list[str]) -> None:
    for y, name in zip(ys, names, strict=True):
        c.line([(x0, y), (x1, y)])
        c.text(x0 - 8, y, name, TextStyle(anchor="end"))


def draw() -> str:
    c = Canvas(660, 325)
    title = TextStyle(anchor="start", weight="600")
    small = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
    # Estrella.
    c.text(30, 24, "Estrella", title)
    star = (230.0, 170.0)
    tips = [(230.0 + 80 * math.cos(math.radians(a)), 170.0 - 80 * math.sin(math.radians(a)))
            for a in (90, 210, 330)]
    for tip in tips:
        _z(c, tip, star, warm=True)
    (ax_, ay), (bx, by), (cx, cy) = tips
    c.line([(40, 60), (ax_, 60), (ax_, ay)])
    c.line([(40, by), (bx, by)])
    c.line([(40, 250), (cx, 250), (cx, cy)])
    for y, name in ((60.0, "a"), (by, "b"), (250.0, "c")):
        c.text(32, y, name, TextStyle(anchor="end"))
    c.circle(*star, 3.5, fill=INK)
    c.text(star[0] + 10, star[1] - 12, "N\N{PRIME}", TextStyle(anchor="start"))
    c.line([star, (star[0], 290), (40, 290)], color=BLUE)
    c.text(32, 290, "N", TextStyle(anchor="end", color=BLUE))
    c.text(40, 312, "neutro (puede no estar)", small)
    # Triángulo.
    c.text(360, 24, "Triángulo", title)
    _lines(c, 370, 420, [70.0, 110.0, 150.0], ["a", "b", "c"])
    top, left, right = (540.0, 60.0), (460.0, 250.0), (620.0, 250.0)
    c.line([(420.0, 70.0), (440.0, 70.0), (440.0, 40.0), (540.0, 40.0), top])
    c.line([(420.0, 110.0), (430.0, 110.0), (430.0, 280.0), (460.0, 280.0), left])
    c.line([(420.0, 150.0), (425.0, 150.0), (425.0, 300.0), (640.0, 300.0), (640.0, 250.0),
            right])
    _z(c, top, left, warm=True)
    _z(c, left, right, warm=True)
    _z(c, right, top, warm=True)
    for p in (top, left, right):
        c.circle(*p, 3.5, fill=INK)
    return c.render()
