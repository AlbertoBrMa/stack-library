"""Capítulo 24: dónde evalúa RK4 alrededor del despeje, sin partir el paso y partiéndolo."""

from figures.plot_axes import Plot, decimal
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL
from figures.svg import Canvas, TextStyle

TC = 1000 / 12          # 83,3 ms
DT = 10.0
T_END = 115.0
Y_RAW, Y_SPLIT = 95.0, 180.0
INSET = 5.0


def _step(c: Canvas, ax: Plot, y: float, t0: float, t1: float, cleared: list[bool]) -> None:
    """Un paso de RK4: el tramo, sus extremos y sus evaluaciones (inicio, medio y final)."""
    c.line([(ax.x(t0), y), (ax.x(t1), y)], color=MUTE, width=1.5)
    for t in (t0, t1):
        c.line([(ax.x(t), y - 8), (ax.x(t), y + 8)], color=MUTE, width=1.5)
    xs = (ax.x(t0) + INSET, ax.x((t0 + t1) / 2), ax.x(t1) - INSET)
    for x, post in zip(xs, cleared, strict=True):
        c.circle(x, y - 14, 3.5, fill=BLUE if post else YEL)


def _note(c: Canvas, x: float, y: float, text: str) -> None:
    width = len(text) * SMALL_SIZE * 0.58 + 8
    c.backdrop(x - width / 2, y - 9, width, 18, radius=3)
    c.text(x, y, text, TextStyle(size=SMALL_SIZE, color=MUTE))


def draw() -> str:
    c = Canvas(640, 290)
    ax = Plot(150, 40, 460, 190, (60, T_END), (0, 1))
    small = TextStyle(size=SMALL_SIZE, color=MUTE)
    for t in range(60, 111, 10):
        c.text(ax.x(t), 240, f"{t} ms", small)
    c.line([(ax.x(TC), 30), (ax.x(TC), 215)], color=INK, width=1, dashed=True)
    c.text(ax.x(TC), 20, f"despeje: {decimal(TC, 1)} ms", TextStyle(size=SMALL_SIZE, color=INK))
    label = TextStyle(size=SMALL_SIZE, color=INK, anchor="end")
    c.text(135, Y_RAW, "sin partir", label)
    c.text(135, Y_SPLIT, "partiendo el paso", label)
    for t0 in (60.0, 70.0, 80.0, 90.0, 100.0):
        _step(c, ax, Y_RAW, t0, t0 + DT, [t >= TC for t in (t0, t0 + DT / 2, t0 + DT)])
    _note(c, ax.x(85), Y_RAW + 24, "un paso, dos redes")
    t0 = 60.0
    while t0 < T_END - DT:
        t1 = TC if t0 < TC < t0 + DT else t0 + DT
        _step(c, ax, Y_SPLIT, t0, t1, [t0 >= TC - 1e-9] * 3)
        t0 = t1
    _note(c, ax.x(TC + DT / 2), Y_SPLIT + 24, "cada paso, una red")
    c.circle(ax.x(61), 272, 3.5, fill=YEL)
    c.text(ax.x(62), 272, "evaluación de RK4 con la matriz de falta", TextStyle(
        size=SMALL_SIZE, color=YEL, anchor="start"))
    c.circle(ax.x(96), 272, 3.5, fill=BLUE)
    c.text(ax.x(97), 272, "con la posterior", TextStyle(size=SMALL_SIZE, color=BLUE,
                                                          anchor="start"))
    return c.render()
