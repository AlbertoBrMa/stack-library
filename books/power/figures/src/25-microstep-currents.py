"""Capítulo 25: corrientes de las dos fases de un paso a paso en micropasos de 1/8."""

import math

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

X0, X1 = 70, 550  # 0 y 360°
Y_TOP, Y_BOTTOM = 40, 300  # +100 % y -100 %
STEPS = 32  # micropasos de 1/8 en un ciclo eléctrico: 8 por cada paso completo de 90°
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def px(deg: float, pct: float) -> tuple[float, float]:
    mid = (Y_TOP + Y_BOTTOM) / 2
    return X0 + deg / 360 * (X1 - X0), mid - pct / 100 * (Y_BOTTOM - Y_TOP) / 2


def stairs(f: float) -> list[tuple[float, float]]:
    """Escalera: cada micropaso mantiene la corriente hasta el siguiente flanco de STEP."""
    pts = []
    for k in range(STEPS):
        pct = 100 * math.cos(math.radians(k * 360 / STEPS - f))
        pts += [px(k * 360 / STEPS, pct), px((k + 1) * 360 / STEPS, pct)]
    return pts


def draw() -> str:
    c = Canvas(X1 + 110, Y_BOTTOM + 52)
    for pct in (100, 71, 0, -71, -100):
        y = px(0, pct)[1]
        dashed = pct != 0
        c.line([(X0, y), (X1, y)], color=MUTE, width=THIN, dashed=dashed)
        c.text(
            X0 - 10,
            y,
            f"{pct} %".replace("-", "\N{MINUS SIGN}"),
            TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE),
        )
    for deg in range(0, 361, 90):
        x = px(deg, 0)[0]
        c.line([(x, Y_TOP), (x, Y_BOTTOM)], color=MUTE, width=THIN, dashed=True)
        c.text(x, Y_BOTTOM + 18, f"{deg}°", SMALL)
    c.text((X0 + X1) / 2, Y_BOTTOM + 40, "ángulo eléctrico (un paso completo cada 90°)", SMALL)
    c.line(stairs(0), color=INK)
    c.line(stairs(90), color=BLUE)
    c.text(
        X1 + 10,
        px(0, 100)[1],
        "fase A (coseno)",
        TextStyle(anchor="start", size=SMALL_SIZE, color=INK),
    )
    c.text(
        X1 + 10,
        px(0, -18)[1],
        "fase B (seno)",
        TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE),
    )
    c.text(
        X1 + 10,
        px(0, 60)[1],
        "paso completo:",
        TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE),
    )
    c.text(X1 + 10, px(0, 46)[1], "±71 %", TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    return c.render()
