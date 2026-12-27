"""Capítulo 4: trabajo por nivel del árbol de recursión en los tres casos del teorema maestro."""

from figures.style import ACCENT, BLUE, MUTE, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

LEVELS = 6
BAR_H = 12
GAP = 4
LEFT = 70
MAX_W = 240
TITLE = TextStyle(anchor="start", weight="600", mono=True)
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")
LEVEL = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end")
PANEL_H = 30 + LEVELS * (BAR_H + GAP) + 18

# (recurrencia, cociente entre un nivel y el anterior, conclusión)
CASES = [
    ("T(n) = 2T(n/2) + n²", 0.5, "r = 1/2: domina la raíz, Θ(n²)"),
    ("T(n) = 2T(n/2) + n", 1.0, "r = 1: todos los niveles igual, Θ(n log n)"),
    ("T(n) = 4T(n/2) + n", 2.0, "r = 2: dominan las hojas, Θ(n²)"),
]


def draw() -> str:
    c = Canvas(600, 10 + len(CASES) * PANEL_H)
    for k, (title, ratio, verdict) in enumerate(CASES):
        top = 10 + k * PANEL_H
        c.text(10, top + 8, title, TITLE)
        biggest = max(ratio**i for i in range(LEVELS))
        tone = WARM if ratio > 1 else ACCENT
        for i in range(LEVELS):
            y = top + 24 + i * (BAR_H + GAP)
            width = MAX_W * ratio**i / biggest
            c.rect(LEFT, y, width, BAR_H, tone=tone, radius=2, width=1)
            c.text(LEFT - 8, y + BAR_H / 2, f"nivel {i}", LEVEL)
        c.text(LEFT + MAX_W + 14, top + 24 + LEVELS * (BAR_H + GAP) / 2, verdict.split(": ")[0],
               TextStyle(size=SMALL_SIZE, color=BLUE, anchor="start", mono=True))
        c.text(LEFT + MAX_W + 14, top + 24 + LEVELS * (BAR_H + GAP) / 2 + 18,
               verdict.split(": ")[1], NOTE)
    return c.render()
