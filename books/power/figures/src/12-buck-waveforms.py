"""Capítulo 12: tensión del nodo sw y corriente de la bobina del buck en modo continuo."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN
from figures.svg import Canvas, TextStyle

LEFT, RIGHT = 90, 640
PERIOD = 180
DUTY = 0.43
SW_HI, SW_LO = 40, 110  # nodo sw: 12 V arriba, 0 V abajo
I_HI, I_LO = 170, 230  # corriente: pico y valle
I_MID = (I_HI + I_LO) / 2
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)


def draw() -> str:
    c = Canvas(RIGHT + 60, 300)
    label = TextStyle(anchor="end", mono=True)
    c.text(LEFT - 12, (SW_HI + SW_LO) / 2, "v(sw)", label)
    c.text(LEFT - 12, I_MID, "iL", label)
    sw: list[tuple[float, float]] = [(LEFT, SW_LO)]
    il: list[tuple[float, float]] = [(LEFT, I_LO)]
    for k in range(3):
        x0 = LEFT + k * PERIOD
        xon = x0 + DUTY * PERIOD
        sw += [(x0, SW_LO), (x0, SW_HI), (xon, SW_HI), (xon, SW_LO), (x0 + PERIOD, SW_LO)]
        il += [(xon, I_HI), (x0 + PERIOD, I_LO)]
    c.line(sw, color=INK)
    c.line(il, color=BLUE)
    end = LEFT + 3 * PERIOD
    c.line([(LEFT, I_MID), (end, I_MID)], color=MUTE, width=THIN, dashed=True)
    c.text(
        LEFT + 0.75 * PERIOD,
        I_MID - 12,
        "media = Isal",
        TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE),
    )
    c.text(end + 6, SW_HI, "Vin", TextStyle(anchor="start", size=SMALL_SIZE, mono=True))
    c.text(end + 6, SW_LO, "≈ 0", TextStyle(anchor="start", size=SMALL_SIZE, mono=True))
    # Cotas del primer periodo: tiempo encendido, apagado y periodo.
    xon = LEFT + DUTY * PERIOD
    y = 22
    c.arrow([(LEFT, y), (xon, y)], color=MUTE, width=THIN, start=True)
    c.text((LEFT + xon) / 2, y - 12, "D·T", SMALL)
    c.arrow([(xon, y), (LEFT + PERIOD, y)], color=MUTE, width=THIN, start=True)
    c.text((xon + LEFT + PERIOD) / 2, y - 12, "(1 \N{MINUS SIGN} D)·T", SMALL)
    # Rizado de corriente, a la derecha del último periodo.
    x = end + 26
    last_peak = LEFT + 2 * PERIOD + DUTY * PERIOD
    c.line([(last_peak, I_HI), (x + 6, I_HI)], color=MUTE, width=THIN, dashed=True)
    c.line([(end, I_LO), (x + 6, I_LO)], color=MUTE, width=THIN, dashed=True)
    c.arrow([(x, I_HI), (x, I_LO)], color=MUTE, width=THIN, start=True)
    c.text(x + 10, I_MID, "ΔI", TextStyle(anchor="start", size=SMALL_SIZE, mono=True))
    c.text(LEFT + 0.2 * PERIOD, I_HI - 2, "sube", SMALL)
    c.text(LEFT + 0.75 * PERIOD, I_HI - 2, "baja", SMALL)
    c.line([(LEFT, 262), (end, 262)], color=MUTE, width=THIN)
    c.text((LEFT + end) / 2, 282, "tiempo →", SMALL)
    return c.render()
