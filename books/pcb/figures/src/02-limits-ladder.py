"""Capítulo 2: la escalera de límites de la entrada del LM2940-N y de la VCC del ATmega328P.

Datos: TI SNVS769J (tablas 6.1, 6.3 y 6.5, versión de 5 V) y Microchip DS40002061A (29.1 y 29.3).
"""

from dataclasses import dataclass

from figures.style import ACCENT, INK, MUTE, MUTED, SMALL_SIZE, THIN, WARM, Tone
from figures.svg import Canvas, TextStyle

LEFT, WIDTH = 30.0, 580.0
BAR = 16.0
MINUS = "\N{MINUS SIGN}"


@dataclass(frozen=True)
class Scale:
    v0: float
    v1: float

    def x(self, v: float) -> float:
        return LEFT + (v - self.v0) / (self.v1 - self.v0) * WIDTH


def bar(c: Canvas, s: Scale, a: float, b: float, y: float, tone: Tone, *, dashed: bool = False,
        label: str = "", right: bool = True, inside: bool = False) -> None:
    c.rect(s.x(a), y - BAR / 2, s.x(b) - s.x(a), BAR, tone=tone, radius=3, dashed=dashed)
    if label and inside:
        c.text((s.x(a) + s.x(b)) / 2, y, label, TextStyle(size=SMALL_SIZE))
    elif label:
        style = TextStyle(size=SMALL_SIZE, anchor="start" if right else "end")
        c.text(s.x(b) + 8 if right else s.x(a) - 8, y, label, style)


def axis(c: Canvas, s: Scale, y: float, ticks: tuple[float, ...], unit: str) -> None:
    c.line([(LEFT, y), (LEFT + WIDTH, y)], color=INK)
    for v in ticks:
        c.line([(s.x(v), y), (s.x(v), y + 5)], color=INK, width=THIN)
        c.text(s.x(v), y + 16, f"{v:g}".replace(".", ",").replace("-", MINUS),
               TextStyle(size=SMALL_SIZE))
    c.text(LEFT + WIDTH, y + 32, unit, TextStyle(size=SMALL_SIZE, anchor="end", color=MUTE))
    c.line([(s.x(0), y), (s.x(0), y - 105)], color=MUTE, width=THIN, dashed=True)


def draw() -> str:
    c = Canvas(640, 420)
    title = TextStyle(anchor="start", weight="600")
    c.text(LEFT, 16, "Entrada del LM2940-N (versión de 5 V)", title)
    s = Scale(-55, 65)
    bar(c, s, 6.25, 26, 45, ACCENT, label="características: 6,25 a 26 V")
    bar(c, s, 6, 26, 70, WARM, label="recomendadas: 6 a 26 V")
    bar(c, s, 0, 60, 95, MUTED, dashed=True, label="máximo absoluto: 60 V durante 100 ms",
        inside=True)
    bar(c, s, -15, 0, 120, MUTED, label=f"{MINUS}15 V continua", right=False)
    bar(c, s, -50, -15, 145, MUTED, dashed=True, label=f"{MINUS}50 V, 100 ms", inside=True)
    c.text(s.x(0) - 6, 168, "inversión de polaridad, garantizada en la tabla",
           TextStyle(size=SMALL_SIZE, anchor="end", color=MUTE))
    axis(c, s, 190, (-50, -30, -15, 0, 6, 26, 40, 60), "V")

    c.text(LEFT, 250, "Alimentación del ATmega328P", title)
    a = Scale(-1, 7)
    bar(c, a, 1.8, 5.5, 285, ACCENT, label="características: 1,8 a 5,5 V", inside=True)
    bar(c, a, 0, 6.0, 310, MUTED, dashed=True, label="máximo absoluto: 6,0 V", inside=True)
    c.text(a.x(0) + 4, 340, f"y cualquier patilla, salvo RESET: de {MINUS}0,5 V a VCC + 0,5 V",
           TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE))
    axis(c, a, 370, (-0.5, 0, 1.8, 2.7, 4.5, 5.5, 6), "V")
    return c.render()
