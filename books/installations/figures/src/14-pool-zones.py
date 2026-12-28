"""Capítulo 14: zonas de una piscina enterrada (ITC-BT-31, alzado de un lado)."""

from typing import Final

from figures.inst_earth import rise, span, zone
from figures.style import ACCENT, BLUE, BLUE_BG, INK, MUTE, WARM, Tone
from figures.svg import Canvas, TextStyle

SCALE: Final = 100.0         # px por metro
EDGE_X: Final = 250.0        # borde del vaso
GROUND_Y: Final = 300.0
DEPTH: Final = 1.4           # m, profundidad del vaso (ejemplo)
POOL_W: Final = 1.6          # m de vaso dibujados
Z1_W: Final = 2.0            # m, ITC-BT-31 2.1 b)
Z2_W: Final = 1.5            # m, ITC-BT-31 2.1 c)
HEIGHT: Final = 2.5          # m, altura de las zonas 1 y 2
WATER: Final = Tone(BLUE_BG, BLUE)


def _px(x: float, y: float) -> tuple[float, float]:
    return EDGE_X + x * SCALE, GROUND_Y - y * SCALE


def _box(x0: float, y0: float, x1: float, y1: float) -> tuple[float, float, float, float]:
    (a, b), (c, d) = _px(x0, y1), _px(x1, y0)
    return a, b, c - a, d - b


def draw() -> str:
    c = Canvas(690, 490)
    zone(c, _box(-POOL_W, -DEPTH, 0, 0), "0", WATER)
    zone(c, _box(-POOL_W, 0, Z1_W, HEIGHT), "", ACCENT)
    zone(c, _box(Z1_W, 0, Z1_W + Z2_W, HEIGHT), "2", WARM)
    c.text(*_px(Z1_W / 2, HEIGHT / 2), "1", TextStyle(weight="bold", color=BLUE))
    basin = [_px(-POOL_W - 0.3, 0), _px(-POOL_W, 0), _px(-POOL_W, -DEPTH), _px(0, -DEPTH),
             _px(0, 0), _px(Z1_W + Z2_W + 0.6, 0)]
    c.line(basin, color=INK, width=2.5)
    small = TextStyle(size=12, color=MUTE)
    c.text(*_px(-POOL_W / 2, -DEPTH / 2 - 0.25), "vaso", small)
    c.text(*_px(Z1_W + Z2_W + 0.3, 0.3), "playa", small)
    top = GROUND_Y - HEIGHT * SCALE - 18
    span(c, _px(0, 0)[0], _px(Z1_W, 0)[0], top, "2 m")
    span(c, _px(Z1_W, 0)[0], _px(Z1_W + Z2_W, 0)[0], top, "1,5 m")
    rise(c, _px(-POOL_W, 0)[0] - 12, GROUND_Y, _px(0, HEIGHT)[1], "2,5 m")
    c.line([_px(0, -DEPTH - 0.1), _px(0, HEIGHT + 0.25)], color=MUTE, dashed=True, width=1)
    c.text(*_px(0, -DEPTH - 0.3), "borde del vaso", small)
    return c.render()
