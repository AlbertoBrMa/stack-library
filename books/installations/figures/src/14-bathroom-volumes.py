"""Capítulo 14: volúmenes de un baño con bañera junto a la pared (ITC-BT-27, alzado)."""

from typing import Final

from figures.inst_earth import rise, span, zone
from figures.style import ACCENT, INK, MUTE, MUTED, WARM, Tone
from figures.svg import Canvas, TextStyle

SCALE: Final = 130.0         # px por metro
WALL_X: Final = 70.0
FLOOR_Y: Final = 380.0
TUB: Final = 0.7             # m, ancho de la bañera desde la pared
RIM: Final = 0.55            # m, altura del borde de la bañera (ejemplo)
V1_TOP: Final = 2.25         # m, ITC-BT-27 2.1.2
V2_W: Final = 0.6            # m, ITC-BT-27 2.1.3
V3_W: Final = 2.4            # m, ITC-BT-27 2.1.4
CEILING: Final = 2.5         # m, techo del baño de ejemplo
PALE: Final = Tone(MUTED.fill, MUTE)


def _px(x: float, y: float) -> tuple[float, float]:
    return WALL_X + x * SCALE, FLOOR_Y - y * SCALE


def _box(x0: float, y0: float, x1: float, y1: float) -> tuple[float, float, float, float]:
    (a, b), (c, d) = _px(x0, y1), _px(x1, y0)
    return a, b, c - a, d - b


def draw() -> str:
    c = Canvas(640, 440)
    v2, v3 = TUB + V2_W, TUB + V2_W + V3_W
    zone(c, _box(v2, 0, v3, V1_TOP), "3", PALE)
    zone(c, _box(TUB, V1_TOP, v2, CEILING), "3", PALE)
    zone(c, _box(TUB, 0, v2, V1_TOP), "2", WARM)
    zone(c, _box(0, V1_TOP, TUB, CEILING), "2", WARM)
    zone(c, _box(0, RIM, TUB, V1_TOP), "1", ACCENT)
    zone(c, _box(0.05, 0.08, TUB - 0.05, RIM), "0", ACCENT)
    tub = [_px(0, RIM), _px(0.05, RIM), _px(0.05, 0.08), _px(TUB - 0.05, 0.08),
           _px(TUB - 0.05, RIM), _px(TUB, RIM), _px(TUB, 0)]
    c.line(tub, color=INK, width=2.5)
    c.line([_px(0, -0.05), _px(0, CEILING + 0.1)], color=INK, width=3)
    c.line([_px(-0.1, 0), _px(v3 + 0.3, 0)], color=INK, width=2)
    c.line([_px(-0.1, CEILING), _px(v3 + 0.3, CEILING)], color=INK, width=2)
    note = TextStyle(anchor="start", size=12, color=MUTE)
    c.text(*_px(v2 + 0.1, CEILING + 0.12), "techo a 2,5 m (fuera de volúmenes sobre el 3)", note)
    c.text(*_px(0.06, RIM + 0.12), "bañera", TextStyle(size=12, color=INK, anchor="start"))
    floor_y = FLOOR_Y + 26
    span(c, _px(TUB, 0)[0], _px(v2, 0)[0], floor_y, "0,6 m")
    span(c, _px(v2, 0)[0], _px(v3, 0)[0], floor_y, "2,4 m")
    span(c, _px(0, 0)[0], _px(TUB, 0)[0], floor_y, "bañera")
    rise(c, WALL_X - 10, FLOOR_Y, _px(0, V1_TOP)[1], "2,25 m")
    return c.render()
