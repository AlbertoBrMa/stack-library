"""Capítulo 16: el triángulo de la Guía de la ITC-BT-22 para las derivaciones de un circuito."""

from figures.grid_oneline import CENTERED, NOTE
from figures.inst_model_faults import max_length
from figures.inst_model_protection import MAGNETIC
from figures.plot_axes import decimal
from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

BREAKER = 16                       # A, curva C (el ejemplo de la Guía de la ITC-BT-22)
MAIN, BRANCH = 2.5, 1.5            # mm², circuito principal y derivaciones
I_MAGNETIC = MAGNETIC["C"][1] * BREAKER
L_MAIN = round(max_length(MAIN, I_MAGNETIC), 1)
L_BRANCH = round(max_length(BRANCH, I_MAGNETIC), 1)
STEP = 10          # m entre derivaciones
SCALE = 9.5        # px por metro
LEFT, TOP = 60.0, 70.0
SHORT = 5.0       # m: el rótulo va a la izquierda para no pisar la hipotenusa


def draw() -> str:
    c = Canvas(640, 420)
    x_end = LEFT + L_MAIN * SCALE
    y_end = TOP + L_BRANCH * SCALE
    c.line([(LEFT, TOP), (x_end, TOP)], color=INK, width=3)
    c.line([(LEFT, TOP), (LEFT, y_end)], color=INK)
    c.line([(LEFT, y_end), (x_end, TOP)], color=MUTE, dashed=True)
    c.circle(LEFT, TOP, 5, fill=INK)
    c.text(LEFT - 14, TOP, "O", TextStyle(size=SMALL_SIZE, anchor="end", color=INK))
    c.text((LEFT + x_end) / 2, TOP - 30,
           f"circuito principal de {decimal(MAIN)} mm²: L = {decimal(L_MAIN)} m", CENTERED)
    c.text(LEFT + 8, y_end + 22, f"L' = {decimal(L_BRANCH)} m ({decimal(BRANCH)} mm² desde O)",
           NOTE)
    for d in range(STEP, int(L_MAIN), STEP):
        x = LEFT + d * SCALE
        length = (L_MAIN - d) * L_BRANCH / L_MAIN
        c.line([(x, TOP), (x, TOP + length * SCALE)], color=BLUE)
        c.text(x, TOP - 12, f"{d} m", TextStyle(size=SMALL_SIZE, color=MUTE))
        short = length < SHORT
        c.text(x - 6 if short else x + 6, TOP + length * SCALE / 2 + 6, f"{decimal(length, 1)} m",
               TextStyle(size=SMALL_SIZE, anchor="end" if short else "start", color=BLUE))
    return c.render()
