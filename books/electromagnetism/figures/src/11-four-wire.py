"""Capítulo 11: la medida a cuatro hilos de la resistencia de una pista de cobre en L."""

from figures.em_induction import meter
from figures.plot_axes import Plot
from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, WARM
from figures.svg import Canvas, TextStyle

WIDTH = 5.0                     # mm de pista
ARM = 60.0                      # mm de cada brazo, medidos por fuera
AXIS = WIDTH / 2
TAPS = {"A": (10.0, AXIS), "C": (35.0, AXIS), "B": (ARM - AXIS, ARM - 10.0)}
PLOT = Plot(150, 40, 330, 330, (0.0, ARM), (0.0, ARM))
TAP_R = 3.5
THICK = 3.0                     # px de los cables de corriente
SOURCE = (70.0, 120.0)          # px del centro de la fuente
VOLTMETER = (240.0, 200.0)      # px del centro del voltímetro
SOURCE_W, SOURCE_H = 90.0, 50.0
DIM_GAP = 22.0
NOTE = ("entre A y C;", "luego entre A y B", "(a trazos)")


def track(c: Canvas) -> None:
    outline = [(0, 0), (ARM, 0), (ARM, ARM), (ARM - WIDTH, ARM), (ARM - WIDTH, WIDTH),
               (0, WIDTH)]
    c.polygon([PLOT.px(x, y) for x, y in outline], fill=WARM.fill, stroke=INK)


def source(c: Canvas) -> None:
    x, y = SOURCE
    c.rect(x - SOURCE_W / 2, y - SOURCE_H / 2, SOURCE_W, SOURCE_H)
    c.text(x, y - 8, "fuente", TextStyle(size=SMALL_SIZE))
    c.text(x, y + 10, "2 A constantes", TextStyle(size=SMALL_SIZE))
    inlet = PLOT.px(0, AXIS)
    c.line([(x, y + SOURCE_H / 2), (x, inlet[1]), inlet], color=BLUE, width=THICK)
    outlet = PLOT.px(ARM - AXIS, ARM)
    top = PLOT.top - 20
    c.line([(x, y - SOURCE_H / 2), (x, top), (outlet[0], top), outlet], color=BLUE, width=THICK)
    small = TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE)
    c.text(inlet[0] - 70, inlet[1] + 16, "entra I", small)
    c.text(outlet[0] + 8, top + 14, "sale I", small)


def taps(c: Canvas) -> None:
    x, y = VOLTMETER
    for name, (tx, ty) in TAPS.items():
        px, py = PLOT.px(tx, ty)
        c.line([(x, y), (px, py)], color=INK, width=THIN, dashed=name == "B")
        c.circle(px, py, TAP_R, fill=INK)
        left = name == "B"
        style = TextStyle(anchor="end" if left else "start")
        c.text(px + (-8 if left else 8), py - 12, name, style)
    meter(c, x, y, "V")
    note = TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE)
    for k, line in enumerate(NOTE):
        c.text(x - 26, y + (k - 1) * 16, line, note)


def dimensions(c: Canvas) -> None:
    y = PLOT.bottom + DIM_GAP
    (ax, _), (cx, _) = PLOT.px(*TAPS["A"]), PLOT.px(*TAPS["C"])
    c.arrow([(ax, y), (cx, y)], width=THIN, start=True)
    c.text((ax + cx) / 2, y + 14, "25 mm: 5 cuadrados", TextStyle(size=SMALL_SIZE))
    c.arrow([(PLOT.left, y + 34), (PLOT.right, y + 34)], color=MUTE, width=THIN, start=True)
    c.text(PLOT.x(ARM / 2), y + 48, "60 mm por fuera; pista de 5 mm",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(PLOT.right + 18, PLOT.y(ARM / 2), "A a B: 9 + 9 cuadrados y la esquina",
           TextStyle(size=SMALL_SIZE, color=MUTE), rotate=-90)


def draw() -> str:
    c = Canvas(560, 470)
    track(c)
    source(c)
    taps(c)
    dimensions(c)
    c.line([PLOT.px(0, 0), PLOT.px(0, WIDTH)], color=BLUE, width=THICK)
    c.line([PLOT.px(ARM - WIDTH, ARM), PLOT.px(ARM, ARM)], color=BLUE, width=THICK)
    return c.render()
