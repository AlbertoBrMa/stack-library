"""Capítulo 16: la red de falta de la IEC 60909, con la fuente equivalente en el punto de falta."""

from figures.grid_faults import impedance, voltage_source
from figures.grid_oneline import fault_mark, ground
from figures.style import BLUE, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

NOTE = TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE)
SMALL = TextStyle(size=SMALL_SIZE)


def _crossed(c: Canvas, x: float, y: float, text: str) -> None:
    """Elemento que el método desprecia: rótulo tachado."""
    c.text(x, y, text, TextStyle(size=SMALL_SIZE, color=MUTE))
    w = len(text) * SMALL_SIZE * 0.29
    c.line([(x - w, y + 6), (x + w, y - 6)], color=MUTE)


def draw() -> str:
    c = Canvas(640, 225)
    top = 70.0
    # Generador pasivo: X''d·KG a tierra
    gx = 70.0
    c.line([(gx, top), (200, top)])
    impedance(c, (gx, top), (gx, top + 90), "")
    c.text(gx - 12, top + 45, "KG·X''d", TextStyle(anchor="end", size=SMALL_SIZE))
    ground(c, gx, top + 90)
    c.text(gx, top - 40, "generador", SMALL)
    c.text(gx, top - 24, "(sin fuente)", TextStyle(size=SMALL_SIZE, color=MUTE))
    # Red de líneas y transformadores
    c.rect(200, top - 30, 200, 60)
    c.text(300, top - 8, "líneas y transformadores", SMALL)
    c.text(300, top + 12, "(transformadores: KT·ZT)", TextStyle(size=SMALL_SIZE, color=MUTE))
    _crossed(c, 250, top + 70, "cargas")
    _crossed(c, 350, top + 70, "capacidades")
    # Nudo k con la fuente equivalente
    kx = 470.0
    c.line([(400, top), (kx, top)])
    c.line([(kx, top - 22), (kx, top + 22)], width=5)
    c.text(kx, top - 34, "k", SMALL)
    sx = kx + 60
    c.line([(kx, top), (sx, top)], color=BLUE)
    c.arrow([(kx + 8, top - 12), (sx - 8, top - 12)], color=BLUE)
    c.text((kx + sx) / 2, top - 26, "Ik''", TextStyle(size=SMALL_SIZE, color=BLUE))
    fault_mark(c, sx, top + 26)
    c.line([(sx, top), (sx, top + 30)], color=BLUE)
    bottom = voltage_source(c, sx, top + 30, "c·Un/√3")
    c.line([bottom, (sx, bottom[1] + 10)], color=BLUE)
    ground(c, sx, bottom[1] + 10)
    c.text(20, 190, "Una sola fuente, en el punto de falta: "
           "c = 1,10 (máximo) o 1,00 (mínimo).", NOTE)
    c.text(20, 210, "Las cargas y las capacidades de las líneas "
           "(en directa e inversa) se desprecian.",
           NOTE)
    return c.render()
