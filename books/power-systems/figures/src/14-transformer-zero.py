"""Capítulo 14: circuito equivalente homopolar de un transformador según su grupo de conexión."""

from figures.grid_faults import impedance
from figures.grid_oneline import TERMINAL_RADIUS, ground, terminal
from figures.style import MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

ROW = 78.0
P_X, Q_X = 160.0, 370.0
LEFT = TextStyle(anchor="start")
NOTE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)


def _row(c: Canvas, y: float, group: str, kind: str, note: str) -> None:
    c.text(16, y, group, LEFT)
    terminal(c, P_X, y)
    terminal(c, Q_X, y)
    c.text(P_X - 8, y, "P", TextStyle(anchor="end", size=SMALL_SIZE))
    c.text(Q_X + 8, y, "Q", TextStyle(anchor="start", size=SMALL_SIZE))
    if kind == "serie":
        impedance(c, (P_X + TERMINAL_RADIUS, y), (Q_X - TERMINAL_RADIUS, y), "Z0")
    elif kind in ("p", "q", "mag"):
        x = P_X + 40 if kind != "q" else Q_X - 40
        side = P_X + TERMINAL_RADIUS if kind != "q" else Q_X - TERMINAL_RADIUS
        c.line([(side, y), (x, y)])
        impedance(c, (x, y), (x, y + 44), "Z0" if kind != "mag" else "Zm0, muy grande")
        ground(c, x, y + 44)
    c.text(Q_X + 30, y, note, NOTE)


def draw() -> str:
    rows = [
        ("YNyn", "serie", "pasa de un lado a otro"),
        ("YNd", "p", "camino a tierra desde la estrella"),
        ("Dyn", "q", "camino a tierra desde la estrella"),
        ("YNy", "mag", "solo la magnetizante homopolar"),
        ("Yy, Yd, Dy, Dd", "abierto", "sin camino homopolar"),
    ]
    c = Canvas(640, 60 + ROW * len(rows))
    c.text(P_X, 18, "lado 1", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(Q_X, 18, "lado 2", TextStyle(size=SMALL_SIZE, color=MUTE))
    for k, (group, kind, note) in enumerate(rows):
        _row(c, 50 + ROW * k, group, kind, note)
    c.text(16, 40 + ROW * len(rows), "Con impedancia de neutro Zn en una estrella: "
           "3·Zn en serie con Z0.",
           NOTE)
    return c.render()
