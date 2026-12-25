"""Capítulo 3: corte de una celda de un MOSFET vertical (fuente arriba, drenador abajo)."""

from figures.style import ACCENT, BLUE, INK, MUTE, MUTED, PLAIN, SMALL_SIZE, SOLID, WARM
from figures.svg import Canvas, TextStyle

MINUS = "\N{MINUS SIGN}"
WIDTH = 640
LEFT = 30
RIGHT = 470
CHIP = RIGHT - LEFT
TOP = 110
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
LABEL = TextStyle(anchor="start")


def draw() -> str:
    c = Canvas(WIDTH, 370)
    # Metal de la fuente: cubre la celda por encima de la puerta y baja a tocar N+ y el cuerpo P.
    c.rect(LEFT, TOP - 62, CHIP, 20, tone=SOLID, radius=0)
    c.text(LEFT + CHIP / 2, TOP - 52, "metal de la fuente (S)", TextStyle(color=SOLID.text))
    for x in (LEFT + 20, RIGHT - 60):
        c.rect(x, TOP - 42, 40, 42, tone=SOLID, radius=0)
    # Deriva N-, sustrato N+ y metal del drenador.
    c.rect(LEFT, TOP, CHIP, 170, tone=PLAIN, radius=0)
    bold = TextStyle(weight="bold")
    c.text(LEFT + CHIP / 2, TOP + 130, f"deriva N{MINUS} (aguanta la tensión)", bold)
    c.rect(LEFT, TOP + 170, CHIP, 50, tone=ACCENT, radius=0)
    c.text(LEFT + CHIP / 2, TOP + 195, "sustrato N+", TextStyle(weight="bold"))
    c.rect(LEFT, TOP + 220, CHIP, 22, tone=SOLID, radius=0)
    c.text(LEFT + CHIP / 2, TOP + 231, "metal del drenador (D)", TextStyle(color=SOLID.text))
    # Dos pozos P con sus islas N+, a los lados.
    for x in (LEFT, RIGHT - 140):
        c.rect(x, TOP, 140, 70, tone=WARM, radius=0)
        island = x + 40 if x == LEFT else x + 20
        c.rect(island, TOP, 80, 24, tone=ACCENT, radius=0)
        c.text(island + 40, TOP + 12, "N+", TextStyle(size=SMALL_SIZE, weight="bold"))
        c.text(x + 70, TOP + 50, "cuerpo P", TextStyle(size=SMALL_SIZE))
    # Puerta sobre el hueco entre los pozos, aislada por el óxido.
    c.rect(LEFT + 90, TOP - 40, CHIP - 180, 40, tone=MUTED, radius=0)
    c.rect(LEFT + 105, TOP - 32, CHIP - 210, 22, tone=ACCENT, radius=0)
    gate_style = TextStyle(color=BLUE, weight="bold")
    c.text(LEFT + CHIP / 2, TOP - 21, "puerta (G) en su óxido", gate_style)
    # Camino de la corriente: sube por la deriva y gira hacia los canales.
    mid = LEFT + CHIP / 2
    c.arrow([(mid, TOP + 165), (mid, TOP + 20), (LEFT + 125, TOP + 8)], color=BLUE, width=2.5)
    c.arrow([(mid, TOP + 20), (RIGHT - 125, TOP + 8)], color=BLUE, width=2.5)
    # Rótulos a la derecha.
    c.text(RIGHT + 10, TOP + 8, "canales", LABEL)
    c.text(RIGHT + 10, TOP + 50, "diodo interno:", LABEL)
    c.text(RIGHT + 10, TOP + 68, f"cuerpo P → N{MINUS}", TextStyle(anchor="start", size=SMALL_SIZE))
    c.line([(RIGHT - 70, TOP + 70), (RIGHT - 70, TOP + 90)], color=INK, dashed=True)
    c.text(RIGHT - 70, TOP + 100, "unión PN", SMALL)
    c.text(LEFT + CHIP / 2, 22, "una de las miles de celdas en paralelo", SMALL)
    return c.render()
