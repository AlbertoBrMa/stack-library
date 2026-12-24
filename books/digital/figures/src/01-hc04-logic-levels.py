"""Capítulo 1: niveles lógicos del 74HC04 a 4,5 V (lo que da la salida y lo que lee la entrada)."""

from figures.style import ACCENT, BLUE, FONT_SIZE, INK, MUTE, MUTED, SMALL_SIZE, THIN, WARM, Tone
from figures.svg import Canvas, TextStyle

TOP = 62
PX_PER_VOLT = 76
AXIS_X = 112
OUT_X, OUT_W = 126, 132
GAP_X = 274
IN_X, IN_W = 346, 150
RIGHT_X = 506
WIDTH = 612
VCC = 4.5
V_OH, V_OL, V_IH, V_IL = 3.98, 0.26, 3.15, 1.35


def y(volts: float) -> float:
    return TOP + (VCC - volts) * PX_PER_VOLT


def band(c: Canvas, x: float, w: float, low: float, high: float, label: str, tone: Tone) -> None:
    c.rect(x, y(high), w, y(low) - y(high), tone=tone, radius=0, dashed=tone is MUTED)
    weight = "normal" if tone is MUTED else "600"
    c.text(x + w / 2, (y(high) + y(low)) / 2, label, TextStyle(color=tone.text, weight=weight))


def margin(c: Canvas, low: float, high: float, value: str) -> None:
    c.arrow([(GAP_X, y(low) - 1), (GAP_X, y(high) + 1)], color=BLUE, start=True)
    mid = (y(high) + y(low)) / 2
    style = TextStyle(size=SMALL_SIZE, anchor="start", color=BLUE)
    c.text(GAP_X + 8, mid - 8, "margen", style)
    c.text(GAP_X + 8, mid + 8, value, style)


def draw() -> str:
    c = Canvas(WIDTH, y(0) + 20)
    header = TextStyle(weight="700")
    c.text(OUT_X + OUT_W / 2, 20, "la salida garantiza", header)
    c.text(IN_X + IN_W / 2, 20, "la entrada lee", header)
    for level in (V_OH, V_OL, V_IH, V_IL):
        c.line([(AXIS_X, y(level)), (RIGHT_X - 6, y(level))], color=MUTE, width=THIN, dashed=True)
    band(c, OUT_X, OUT_W, V_OH, VCC, '"1"', ACCENT)
    band(c, OUT_X, OUT_W, 0, V_OL, '"0"', WARM)
    band(c, IN_X, IN_W, V_IH, VCC, '"1" seguro', ACCENT)
    band(c, IN_X, IN_W, V_IL, V_IH, "zona prohibida", MUTED)
    band(c, IN_X, IN_W, 0, V_IL, '"0" seguro', WARM)
    margin(c, V_IH, V_OH, "0,83 V")
    margin(c, V_OL, V_IL, "1,09 V")
    c.line([(AXIS_X, y(VCC) - 10), (AXIS_X, y(0))], color=INK)
    left = TextStyle(size=SMALL_SIZE, anchor="end", color=INK)
    for volts, text in ((VCC, "4,5 V"), (V_OH, "V_OH = 3,98 V"), (V_OL, "V_OL = 0,26 V")):
        c.line([(AXIS_X - 5, y(volts)), (AXIS_X, y(volts))], color=INK)
        c.text(AXIS_X - 9, y(volts), text, left)
    c.line([(AXIS_X - 5, y(0)), (AXIS_X, y(0))], color=INK)
    c.text(AXIS_X - 9, y(0) + 6, "0 V", left)
    c.text(AXIS_X - 9, y(VCC) - 22, "tensión", TextStyle(size=FONT_SIZE, anchor="end", color=MUTE))
    right = TextStyle(size=SMALL_SIZE, anchor="start", color=INK)
    c.text(RIGHT_X, y(V_IH), "V_IH = 3,15 V", right)
    c.text(RIGHT_X, y(V_IL), "V_IL = 1,35 V", right)
    return c.render()
