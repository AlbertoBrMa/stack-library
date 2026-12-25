"""Capítulo 7: las etapas del encendido y del apagado de un MOSFET con carga inductiva fijada."""

from figures.style import BLUE, MUTE, SMALL_SIZE, YEL_BG, Tone
from figures.svg import Canvas, Point, TextStyle

WIDTH = 660
LEFT = 70
ROW = 100
TOP = 40
AMP = 60
# Instantes (px) del encendido y del apagado: inicio, umbral, meseta, fin de meseta, final.
ON = (LEFT + 10, LEFT + 60, LEFT + 100, LEFT + 160, LEFT + 260)
OFF = (LEFT + 300, LEFT + 360, LEFT + 420, LEFT + 470, LEFT + 560)
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
LABEL = TextStyle(anchor="end")


def base(row: int) -> float:
    return TOP + ROW * row + AMP


def trace(canvas: Canvas, row: int, levels: list[tuple[float, float]]) -> None:
    y0 = base(row)
    canvas.line([(x, y0 - AMP * v) for x, v in levels], color=BLUE, width=2)


def shade(canvas: Canvas, x0: float, x1: float, tone: Tone) -> None:
    canvas.rect(x0, TOP - 10, x1 - x0, ROW * 3 - 10, tone=tone, radius=0, width=0)


def stage_marks(canvas: Canvas, xs: tuple[float, ...], labels: tuple[str, ...]) -> None:
    for x0, x1, text in zip(xs, xs[1:], labels, strict=False):
        canvas.text((x0 + x1) / 2, TOP + ROW * 3 - 4, text, SMALL)
    for x in xs[1:-1]:
        canvas.line([(x, TOP - 10), (x, TOP + ROW * 3 - 20)], color=MUTE, width=1, dashed=True)


def draw() -> str:
    canvas = Canvas(WIDTH, TOP + ROW * 3 + 30)
    warm = Tone(YEL_BG, YEL_BG)
    shade(canvas, ON[1], ON[3], warm)
    shade(canvas, OFF[1], OFF[3], warm)
    stage_marks(canvas, ON, ("1", "2", "3", "4"))
    stage_marks(canvas, OFF, ("4", "3", "2", "1"))
    canvas.text((ON[0] + ON[4]) / 2, 14, "encendido", TextStyle())
    canvas.text((OFF[0] + OFF[4]) / 2, 14, "apagado", TextStyle())
    for row, name in enumerate(("V_GS", "I_D", "V_DS")):
        canvas.text(LEFT - 12, base(row) - AMP / 2, name, LABEL)
        canvas.line([(LEFT, base(row)), (WIDTH - 10, base(row))], color=MUTE, width=1)
    vt, vpl = 0.3, 0.45
    vgs: list[Point] = [
        (ON[0], 0), (ON[1], vt), (ON[2], vpl), (ON[3], vpl), (ON[4] - 40, 0.95), (ON[4], 1),
        (OFF[0], 1), (OFF[1], vpl), (OFF[2], vpl), (OFF[3], vt), (OFF[4], 0), (WIDTH - 10, 0),
    ]
    trace(canvas, 0, vgs)
    canvas.text(ON[2] + 30, base(0) - AMP * vpl - 18, "meseta V_pl", SMALL)
    trace(canvas, 1, [(ON[0], 0), (ON[1], 0), (ON[2], 0.8), (OFF[2], 0.8), (OFF[3], 0),
                      (WIDTH - 10, 0)])
    trace(canvas, 2, [(ON[0], 0.8), (ON[2], 0.8), (ON[3], 0.02), (OFF[1], 0.02), (OFF[2], 0.8),
                      (WIDTH - 10, 0.8)])
    return canvas.render()
