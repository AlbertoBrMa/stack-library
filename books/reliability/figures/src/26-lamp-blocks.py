"""Capítulo 26: diagrama de bloques de la lámpara de referencia con sus puntos de prueba."""

from figures.style import ACCENT, BLUE, INK, MUTE, PLAIN, SMALL_SIZE, WARM, Tone
from figures.svg import Canvas, TextStyle

SMALL = TextStyle(size=SMALL_SIZE)
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE)


def caja(c: Canvas, x: float, y: float, w: float, h: float, lineas: list[str], tone: Tone) -> None:
    c.rect(x, y, w, h, tone=tone)
    y0 = y + h / 2 - 9 * (len(lineas) - 1)
    for k, texto in enumerate(lineas):
        c.text(x + w / 2, y0 + 18 * k, texto, SMALL if k else TextStyle(weight="600"))


def punto(c: Canvas, x: float, y: float, nombre: str, dy: float = -14, dx: float = 0) -> None:
    c.circle(x, y, 4, fill=BLUE)
    anchor = "middle" if dx == 0 else ("start" if dx > 0 else "end")
    style = TextStyle(size=SMALL_SIZE, color=BLUE, weight="600", anchor=anchor)
    c.text(x + dx, y + dy, nombre, style)


def draw() -> str:
    c = Canvas(680, 400)
    y = 60.0
    caja(c, 10, y, 120, 80, ["USB tipo C", "5 V", "CC1, CC2: 5,1 kΩ"], PLAIN)
    caja(c, 175, y, 150, 80, ["Cargador", "tipo TP4056", "R_PROG 2,4 kΩ"], ACCENT)
    caja(c, 370, y, 150, 80, ["Celda 18650", "2,0 Ah", "+ protección DW01A"], WARM)
    caja(c, 565, y, 105, 80, ["Interruptor"], PLAIN)
    for x0, x1 in ((130, 175), (325, 370), (520, 565)):
        c.arrow([(x0, y + 40), (x1, y + 40)])
    punto(c, 152, y + 40, "TP1")
    punto(c, 250, y + 80, "TP2", dy=16)
    c.text(250, y + 116, "PROG: 1 V = 0,5 A", NOTE)
    punto(c, 400, y + 80, "TP3", dy=16)
    c.text(400, y + 116, "bornes de la celda", NOTE)
    punto(c, 542, y + 40, "TP4")
    c.text(250, y - 22, "LED de estado: rojo cargando, verde cargada", NOTE)
    # Las seis ramas de LED.
    top = 240.0
    c.line([(617, y + 80), (617, top - 20), (90, top - 20)], color=INK)
    punto(c, 617, top - 50, "TP5", dy=0, dx=10)
    for k in range(6):
        x = 90 + 95 * k
        c.line([(x, top - 20), (x, top)], color=INK)
        c.rect(x - 10, top, 20, 40, tone=PLAIN, radius=2)
        c.text(x + 16, top + 20, "47 Ω", TextStyle(size=SMALL_SIZE, anchor="start"))
        c.line([(x, top + 40), (x, top + 62)], color=INK)
        c.polygon([(x - 10, top + 62), (x + 10, top + 62), (x, top + 80)], fill=BLUE)
        c.line([(x - 10, top + 80), (x + 10, top + 80)], color=BLUE, width=2)
        c.line([(x, top + 80), (x, top + 100), ], color=INK)
    c.line([(90, top + 100), (565, top + 100)], color=INK)
    c.text(630, top + 100, "masa", TextStyle(size=SMALL_SIZE, anchor="start"))
    c.line([(565, top + 100), (625, top + 100)], color=INK)
    for yy in (top, top + 40):
        c.circle(90, yy, 4, fill=BLUE)
    c.line([(68, top), (64, top), (64, top + 40), (68, top + 40)], color=BLUE, width=1)
    c.text(58, top + 20, "TP6", TextStyle(size=SMALL_SIZE, color=BLUE, weight="600", anchor="end"))
    c.text(325, top + 126, "seis ramas en paralelo: LED blanco y 47 Ω; TP6, en los extremos de cada"
           " resistencia", NOTE)
    return c.render()
