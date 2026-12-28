"""Capítulo 27: fuga permanente pesimista por diferencial, antes y después de repartir."""

from figures.inst_cables import Bar, margin_bars
from figures.plot_axes import decimal
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

LIMIT_MA = 9.0                   # 30 % de 30 mA (GUÍA-BT-24)
BEFORE = (("ID1 (C1 a C5)", 21.75), ("ID2 (C6 a C10)", 17.85))
AFTER = (("ID1 (C1, C3)", 7.0), ("ID2 (C4, C6)", 7.0), ("ID3 (C8, C10)", 8.7),
         ("ID4 (C2, C7)", 8.25), ("ID5 (C5, C9)", 8.65))
TITLE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def _bars(rows: tuple[tuple[str, float], ...]) -> list[Bar]:
    return [Bar(name, leak, LIMIT_MA, f"{decimal(leak)} mA") for name, leak in rows]


def draw() -> str:
    c = Canvas(640, 330)
    c.text(20, 20, "caja: 9 mA, el 30 % de 30 mA; relleno: fuga permanente en el caso pesimista",
           TITLE)
    c.text(20, 52, "con dos diferenciales (capítulo 12)", TITLE)
    y = margin_bars(c, 20, 66, 420, _bars(BEFORE), label_width=130)
    c.text(20, y + 14, "con cinco diferenciales (esta memoria)", TITLE)
    margin_bars(c, 20, y + 28, 420, _bars(AFTER), label_width=130)
    return c.render()
