"""Capítulo 4: el método de los dos vatímetros (Aron) en una carga trifásica sin neutro."""

from figures.style import ACCENT, BLUE, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle


def _wattmeter(c: Canvas, x: float, y: float, name: str, lead_to: float) -> None:
    c.circle(x, y, 18, fill=ACCENT.fill, stroke=ACCENT.stroke)
    c.text(x, y, name, TextStyle(size=SMALL_SIZE, color=BLUE))
    c.line([(x, y + 18), (x, lead_to)], color=BLUE, dashed=True)
    c.circle(x, lead_to, 3, fill=BLUE)


def draw() -> str:
    c = Canvas(620, 260)
    ys = {"a": 50.0, "b": 120.0, "c": 190.0}
    for name, y in ys.items():
        c.text(22, y, name, TextStyle(anchor="end"))
    c.line([(30, ys["a"]), (142, ys["a"])])
    c.line([(178, ys["a"]), (440, ys["a"])])
    c.line([(30, ys["b"]), (242, ys["b"])])
    c.line([(278, ys["b"]), (440, ys["b"])])
    c.line([(30, ys["c"]), (440, ys["c"])])
    _wattmeter(c, 160, ys["a"], "W1", ys["c"])
    _wattmeter(c, 260, ys["b"], "W2", ys["c"])
    c.rect(440, 30, 150, 180, radius=6)
    c.text(515, 110, "carga trifásica", TextStyle())
    c.text(515, 132, "estrella o triángulo", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(515, 150, "equilibrada o no", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(30, 235, "cada vatímetro: corriente de su línea y tensión de su línea respecto a c",
           TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    c.text(340, 12, "P = W1 + W2", TextStyle(color=INK))
    return c.render()
