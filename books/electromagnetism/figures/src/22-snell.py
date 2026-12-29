"""Capítulo 22: reflexión y refracción en la frontera entre el aire y un vidrio."""

import math

from figures.em_model_waves import N_GLASS, snell
from figures.geometry import polar
from figures.plot_axes import decimal
from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, Point, TextStyle

CENTER = (320.0, 150.0)
RAY = 125.0
ARC = 42.0
THETA_I = math.radians(45)


def arc(c: Canvas, start_deg: float, end_deg: float, radius: float, color: str) -> None:
    steps = 24
    pts = [polar(CENTER, radius, start_deg + (end_deg - start_deg) * k / steps)
           for k in range(steps + 1)]
    c.line(pts, color=color, width=THIN)


def angle_label(c: Canvas, mid_deg: float, text: str, color: str) -> None:
    x, y = polar(CENTER, ARC + 16, mid_deg)
    c.text(x, y, text, TextStyle(size=SMALL_SIZE, color=color))


def draw() -> str:
    c = Canvas(640, 320)
    cx, cy = CENTER
    c.polygon([(40, cy), (600, cy), (600, 290), (40, 290)], fill=BLUE_BG)
    c.line([(40, cy), (600, cy)], color=INK)
    c.line([(cx, 20), (cx, 290)], color=MUTE, width=THIN, dashed=True)
    theta_t = snell(1.0, N_GLASS, THETA_I) or 0.0
    up, down = 90.0, -90.0
    incident_from: Point = polar(CENTER, RAY, up + math.degrees(THETA_I))
    c.arrow([incident_from, CENTER], color=BLUE)
    c.arrow([CENTER, polar(CENTER, RAY, up - math.degrees(THETA_I))], color=BLUE, width=THIN)
    c.arrow([CENTER, polar(CENTER, RAY, down + math.degrees(theta_t))], color=YEL)
    arc(c, up, up + math.degrees(THETA_I), ARC, BLUE)
    arc(c, up - math.degrees(THETA_I), up, ARC, BLUE)
    arc(c, down, down + math.degrees(theta_t), ARC, YEL)
    angle_label(c, up + math.degrees(THETA_I) / 2, "θi", BLUE)
    angle_label(c, up - math.degrees(THETA_I) / 2, "θr", BLUE)
    angle_label(c, down + math.degrees(theta_t) / 2, "θt", YEL)
    summary = (f"θi = θr = {decimal(math.degrees(THETA_I), 0)}°, "
               f"θt = {decimal(math.degrees(theta_t), 1)}°")
    c.text(590, 30, summary, TextStyle(anchor="end", color=INK))
    c.text(50, 30, "aire, n1 = 1", TextStyle(anchor="start"))
    c.text(50, 275, f"vidrio, n2 = {decimal(N_GLASS)}", TextStyle(anchor="start"))
    c.text(590, 275, "n1·sen θi = n2·sen θt", TextStyle(anchor="end", color=INK))
    return c.render()
