"""Capítulo 11: los runs de 315 elementos al azar en CPython 3.15 y su árbol de fusiones."""

from figures.style import ACCENT, MUTE, PLAIN, SMALL_SIZE
from figures.svg import Canvas, TextStyle

N = 315
MAX_MINRUN = 64
LEFT = 70
WIDTH = 540
ROW_H = 30
ROW_GAP = 22
TOP = 40
GAP = 4


def runs_315(n: int) -> list[int]:
    """Longitudes de los runs con la regla de minrun_next() de la 3.15 (datos al azar)."""
    e = 0
    while (n >> e) >= MAX_MINRUN:
        e += 1
    mask, current, total, out = (1 << e) - 1, 0, 0, []
    while total < n:
        current += n
        length = current >> e
        current &= mask
        out.append(length)
        total += length
    return out


def powerloop(s1: int, n1: int, n2: int, n: int) -> int:
    """La «potencia» de la frontera entre dos runs, como powerloop() de listobject.c."""
    result, a = 0, 2 * s1 + n1
    b = a + n1 + n2
    while True:
        result += 1
        if a >= n:
            a, b = a - n, b - n
        elif b >= n:
            return result
        a, b = a << 1, b << 1


def draw() -> str:
    lengths = runs_315(N)
    scale = WIDTH / N
    c = Canvas(LEFT + WIDTH + 20, TOP + 4 * (ROW_H + ROW_GAP) + 16)
    label = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end")
    c.text(LEFT + WIDTH / 2, 12, "potencia de cada frontera (profundidad en el árbol ideal)",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    level = lengths
    for depth in range(4):
        y = TOP + depth * (ROW_H + ROW_GAP)
        c.text(LEFT - 10, y + ROW_H / 2, "runs" if depth == 0 else f"fusión {depth}", label)
        start = 0
        for k, length in enumerate(level):
            x = LEFT + start * scale
            tone = ACCENT if depth == 0 else PLAIN
            c.rect(x + GAP / 2, y, length * scale - GAP, ROW_H, tone=tone)
            c.text(x + length * scale / 2, y + ROW_H / 2, str(length),
                   TextStyle(mono=True))
            if depth == 0 and k + 1 < len(level):
                power = powerloop(start, length, level[k + 1], N)
                bx = LEFT + (start + length) * scale
                c.text(bx, y - 10, str(power), TextStyle(size=SMALL_SIZE, color=MUTE, mono=True))
            start += length
        level = [level[i] + level[i + 1] for i in range(0, len(level) - 1, 2)]
    return c.render()
