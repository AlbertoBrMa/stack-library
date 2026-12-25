"""Capítulo 25: conmutación en seis pasos de un brushless con sensores Hall."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

X0, W = 90, 90  # inicio y ancho de cada sector de 60°
HALL = {"H1": "111000", "H2": "001110", "H3": "100011"}
PHASES = {"A": "++f--f", "B": "-f++f-", "C": "f--f++"}
PAIRS = (
    "A+B\N{MINUS SIGN}",
    "A+C\N{MINUS SIGN}",
    "B+C\N{MINUS SIGN}",
    "B+A\N{MINUS SIGN}",
    "C+A\N{MINUS SIGN}",
    "C+B\N{MINUS SIGN}",
)
ROW = 44
PHROW = 70
BOTTOM = 70 + 3 * ROW + 0.3 * ROW + 3 * PHROW
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
LABEL = TextStyle(anchor="end", size=14)


def hall_row(c: Canvas, y: float, bits: str) -> None:
    pts = []
    for k, bit in enumerate(bits):
        level = y - 14 if bit == "1" else y + 14
        pts += [(X0 + k * W, level), (X0 + (k + 1) * W, level)]
    c.line(pts, color=BLUE)


def phase_row(c: Canvas, y: float, states: str) -> None:
    for k, state in enumerate(states):
        x1, x2 = X0 + k * W, X0 + (k + 1) * W
        if state == "f":
            c.line([(x1, y), (x2, y)], color=MUTE, dashed=True)
            c.text((x1 + x2) / 2, y - 10, "al aire", SMALL)
        else:
            level = y - 14 if state == "+" else y + 14
            c.line([(x1, level), (x2, level)], color=INK if state == "+" else YEL, width=2.5)
            c.text(
                (x1 + x2) / 2,
                level + (-11 if state == "+" else 12),
                "VM" if state == "+" else "masa",
                SMALL,
            )


def draw() -> str:
    c = Canvas(X0 + 6 * W + 30, BOTTOM + 50)
    for k in range(7):
        x = X0 + k * W
        c.line([(x, 30), (x, BOTTOM)], color=MUTE, width=THIN, dashed=True)
        c.text(x, BOTTOM + 16, f"{60 * k}°", SMALL)
    for k, pair in enumerate(PAIRS):
        c.text(X0 + (k + 0.5) * W, 20, pair, TextStyle(size=14, weight="600"))
        code = "".join(HALL[h][k] for h in HALL)
        c.text(X0 + (k + 0.5) * W, 42, code, TextStyle(size=SMALL_SIZE, color=BLUE, mono=True))
    y = 70 + ROW / 2
    for name, bits in HALL.items():
        c.text(X0 - 14, y, name, LABEL)
        hall_row(c, y, bits)
        y += ROW
    y += ROW * 0.3 + (PHROW - ROW) / 2
    for name, states in PHASES.items():
        c.text(X0 - 14, y, f"fase {name}", LABEL)
        phase_row(c, y, states)
        y += PHROW
    c.text(X0 + 3 * W, BOTTOM + 38, "ángulo eléctrico", SMALL)
    return c.render()
