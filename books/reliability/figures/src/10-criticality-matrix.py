"""Capítulo 10: matriz de criticidad (severidad frente a ocurrencia) del FMEA de la planta."""

from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

CELL = 38
LEFT, TOP = 70, 40
ROWS = {  # (S, O): filas del FMEA
    (9, 3): "1", (3, 3): "2, 8", (6, 5): "3", (6, 4): "4", (3, 2): "5, 10",
    (5, 4): "6", (9, 2): "7", (2, 4): "9",
}


# Zonas de ejemplo: (severidad mínima, ocurrencia mínima) desde las que empieza cada prioridad.
HIGH = ((9, 2), (7, 4), (5, 7))
MEDIUM = ((7, 1), (5, 3), (3, 6))


def inside(s: int, o: int, zone: tuple[tuple[int, int], ...]) -> bool:
    return any(s >= s_min and o >= o_min for s_min, o_min in zone)


def draw() -> str:
    c = Canvas(520, 530)
    for s in range(1, 11):
        for o in range(1, 11):
            tone = ACCENT if inside(s, o, HIGH) else WARM if inside(s, o, MEDIUM) else PLAIN
            x, y = LEFT + (s - 1) * CELL, TOP + (10 - o) * CELL
            c.rect(x, y, CELL, CELL, tone=tone, radius=0, width=0.5)
    axis = TextStyle(size=SMALL_SIZE, color=MUTE)
    for k in range(1, 11):
        c.text(LEFT + (k - 0.5) * CELL, TOP + 10 * CELL + 14, str(k), axis)
        c.text(LEFT - 12, TOP + (10.5 - k) * CELL, str(k), axis)
    c.text(LEFT + 5 * CELL, TOP + 10 * CELL + 38, "severidad S", axis)
    c.text(LEFT - 24, TOP - 16, "ocurrencia O", TextStyle(size=SMALL_SIZE, color=MUTE,
                                                           anchor="start"))
    for (s, o), label in ROWS.items():
        cx, cy = LEFT + (s - 0.5) * CELL, TOP + (10.5 - o) * CELL
        c.circle(cx, cy, 13 if "," not in label else 16, fill=BLUE)
        c.text(cx, cy, label, TextStyle(size=SMALL_SIZE, weight="700",
                                        color="var(--bg, #faf8f4)"))
    legend = [(PLAIN, "prioridad baja"), (WARM, "media"), (ACCENT, "alta")]
    for k, (tone, text) in enumerate(legend):
        c.rect(LEFT + k * 140, TOP + 10 * CELL + 58, 16, 16, tone=tone, radius=2)
        c.text(LEFT + k * 140 + 22, TOP + 10 * CELL + 66, text,
               TextStyle(size=SMALL_SIZE, anchor="start", color=INK))
    return c.render()
