"""Capítulo 3: esquemas 2.1 y 2.2.2 de la ITC-BT-12 (un usuario y contadores centralizados)."""

from figures import grid_oneline as g
from figures import inst_symbols as s
from figures.grid_oneline import NOTE as START_NOTE
from figures.style import MUTE, SMALL_SIZE, Tone
from figures.svg import Canvas, Point, TextStyle

TITLE = TextStyle(size=SMALL_SIZE, weight="600")
NOTE = TextStyle(size=SMALL_SIZE, anchor="end", color=MUTE)
X_ONE, X_MANY = 110.0, 470.0
BRANCHES = (-110.0, 0.0, 110.0)
CABLE = 46.0


def boxed(c: Canvas, x: float, top: float, bottom: float, name: str, width: float = 44) -> None:
    """Recuadro discontinuo de una caja (CPM, CGP) con su nombre a la izquierda."""
    c.rect(x - 22, top + 2, width, bottom - top - 4, dashed=True, tone=Tone("none", MUTE), radius=3)
    c.text(x - 28, (top + bottom) / 2, name, NOTE)


def cable(c: Canvas, start: Point, label: str, length: float = CABLE) -> Point:
    end = (start[0], start[1] + length)
    g.feeder(c, start, end, label)
    return end


def one_user(c: Canvas) -> None:
    c.text(X_ONE + 60, 20, "2.1: un solo usuario", TITLE)
    p = cable(c, (X_ONE, 44), "acometida")
    top = p[1]
    p = s.fuse(c, X_ONE, p[1], "fusible")
    p = s.meter(c, X_ONE, p[1], "contador")
    boxed(c, X_ONE, top, p[1], "CPM", 130)
    p = cable(c, p, "derivación individual", 70)
    p = s.breaker(c, X_ONE, p[1], "IGA")
    g.load(c, X_ONE, p[1], "vivienda")


def many_users(c: Canvas) -> None:
    c.text(X_MANY, 20, "2.2.2: contadores centralizados", TITLE)
    p = cable(c, (X_MANY, 44), "acometida", 30)
    top = p[1]
    p = s.fuse(c, X_MANY, p[1], "")
    boxed(c, X_MANY, top, p[1], "CGP")
    p = cable(c, p, "línea general de alimentación", 40)
    p = s.switch(c, X_MANY, p[1], "interruptor general de maniobra")
    bus_y = p[1] + 14
    c.line([p, (X_MANY, bus_y)])
    g.bus(c, X_MANY + BRANCHES[0] - 20, X_MANY + BRANCHES[-1] + 20, bus_y)
    c.text(X_MANY + BRANCHES[-1] + 26, bus_y, "embarrado general",
           TextStyle(size=SMALL_SIZE, anchor="start"))
    for dx in BRANCHES:
        x = X_MANY + dx
        q = s.fuse(c, x, bus_y)
        q = s.meter(c, x, q[1])
        q = cable(c, q, "", 60)
        q = s.breaker(c, x, q[1])
        g.load(c, x, q[1])
    right = X_MANY + BRANCHES[-1] + 30
    notes = ((23, "fusibles de seguridad"), (62, "contadores"),
             (116, "derivaciones individuales"), (166, "IGA en cada vivienda"))
    for dy, text in notes:
        y = bus_y + dy
        c.text(right, y, text, START_NOTE)


def draw() -> str:
    c = Canvas(820, 430)
    one_user(c)
    many_users(c)
    c.line([(270, 30), (270, 410)], color=MUTE, dashed=True)
    return c.render()
