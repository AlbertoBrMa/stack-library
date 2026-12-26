"""Capítulo 6: las tres etapas de mariposas de la FFT de 8 puntos."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

N = 8
ROW_GAP = 44
TOP = 50
COLUMNS = [130, 260, 390, 520]
SUPERSCRIPTS = "\N{SUPERSCRIPT ZERO}\N{SUPERSCRIPT ONE}\N{SUPERSCRIPT TWO}\N{SUPERSCRIPT THREE}"


def bit_reverse(i: int, bits: int) -> int:
    r = 0
    for _ in range(bits):
        r = (r << 1) | (i & 1)
        i >>= 1
    return r


def row(i: int) -> float:
    return TOP + i * ROW_GAP


def twiddle(k: int) -> str:
    return f"W\N{SUBSCRIPT EIGHT}{SUPERSCRIPTS[k]}"


def draw() -> str:
    c = Canvas(660, 430)
    small = TextStyle(size=SMALL_SIZE, color=MUTE)
    mono = TextStyle(anchor="end", mono=True)
    for i in range(N):
        c.text(COLUMNS[0] - 14, row(i), f"x[{bit_reverse(i, 3)}]", mono)
        c.text(COLUMNS[-1] + 14, row(i), f"X[{i}]", TextStyle(anchor="start", mono=True))
    for stage in range(3):
        size, left, right = 2 ** (stage + 1), COLUMNS[stage], COLUMNS[stage + 1]
        half, step = size // 2, N // size
        c.text((left + right) / 2, row(N - 1) + 40, f"etapa {stage + 1}", small)
        for start in range(0, N, size):
            for k in range(half):
                top, bottom = start + k, start + k + half
                for a, b in ((top, top), (top, bottom), (bottom, top), (bottom, bottom)):
                    color = BLUE if a == bottom else INK
                    c.line([(left, row(a)), (right, row(b))], color=color, width=1.2)
                c.backdrop(left + 5, row(bottom) + 6, 30, 20, radius=3)
                c.text(left + 7, row(bottom) + 16, twiddle(k * step),
                       TextStyle(color=BLUE, anchor="start"))
                c.text(right - 6, row(bottom) + 15, "\N{MINUS SIGN}1",
                       TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    for x in COLUMNS:
        for i in range(N):
            c.circle(x, row(i), 3.5, fill=INK)
    return c.render()
