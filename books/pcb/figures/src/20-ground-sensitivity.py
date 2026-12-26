"""Capítulo 20: gramos de error de la báscula por milivoltio en cada masa (de su simulación)."""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, TextStyle, num

# (masa desplazada 1 mV, error en gramos): resultados de la netlist del capítulo 20.
ROWS = [
    ("solo la del puente", -0.487),
    ("solo la del trimmer", 0.487),
    ("puente y trimmer juntas", 0.0),
    ("solo la del divisor de la referencia", 0.232),
    ("solo la de los operacionales", 0.0),
    ("toda la zona analógica frente al ADC", 0.232),
]
ZERO_X, SCALE = 460, 250  # px del cero y px por gramo
TOP, ROW = 40, 38


def draw() -> str:
    c = Canvas(640, TOP + ROW * len(ROWS) + 60)
    label = TextStyle(anchor="end", size=SMALL_SIZE, color=INK)
    for k, (name, grams) in enumerate(ROWS):
        y = TOP + k * ROW
        c.text(ZERO_X - SCALE * 0.5 - 70, y + ROW / 2, name, label)
        if grams:
            x0 = min(ZERO_X, ZERO_X + grams * SCALE)
            c.rect(x0, y + 8, abs(grams) * SCALE, ROW - 16, tone=Tone(BLUE_BG, BLUE), radius=2,
                   width=THIN)
        anchor = "start" if grams >= 0 else "end"
        offset = 6 if grams >= 0 else -6
        value = f"{grams:+.2f} g".replace(".", ",").replace("+0,00", "0")
        value = value.replace("-", "\N{MINUS SIGN}")
        c.text(ZERO_X + grams * SCALE + offset, y + ROW / 2, value,
               TextStyle(anchor=anchor, size=SMALL_SIZE, color=BLUE))
    bottom = TOP + ROW * len(ROWS)
    c.line([(ZERO_X, TOP - 6), (ZERO_X, bottom + 4)], color=INK, width=THIN)
    for g in (-0.5, 0.5):
        x = ZERO_X + g * SCALE
        c.line([(x, bottom), (x, bottom + 5)], color=MUTE, width=THIN)
        c.text(x, bottom + 16, num(g).replace(".", ",").replace("-", "\N{MINUS SIGN}"),
               TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(ZERO_X, bottom + 16, "0", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(ZERO_X, TOP - 20, "error por cada milivoltio de masa (g)",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(320, bottom + 42, "en la entrada, 1 mV diferencial serían 200 g",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
