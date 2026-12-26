"""Capítulo 3: de las coordenadas de un pad en la huella a sus coordenadas en la placa.

El LED D1 del diseño led-demo: en la huella, el pad 1 está en el origen y el pad 2 en (2,54, 0);
en la placa, la huella está en (124, 108,73) girada 180°, así que el pad 2 cae en (121,46, 108,73).
"""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL, Tone
from figures.svg import Canvas, TextStyle

S = 40.0  # px por mm
PAD = 1.8 * S


def axes(c: Canvas, ox: float, oy: float, label: str) -> None:
    c.arrow([(ox, oy), (ox + 3.6 * S, oy)], color=INK)
    c.arrow([(ox, oy), (ox, oy + 2.0 * S)], color=INK)
    small = TextStyle(size=SMALL_SIZE, color=INK, anchor="start")
    c.text(ox + 3.6 * S + 6, oy, "x", small)
    c.text(ox + 8, oy + 2.0 * S - 4, "y", small)
    c.text(ox - PAD / 2 - 8, oy, label, TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))


def pads(c: Canvas, x1: float, x2: float, y: float) -> None:
    """Pad 1 cuadrado en x1 y pad 2 redondo en x2, con su taladro."""
    c.rect(x1 - PAD / 2, y - PAD / 2, PAD, PAD, radius=2,
           tone=Tone(YEL, YEL), width=0)
    c.circle(x2, y, PAD / 2, fill=YEL)
    for x in (x1, x2):
        c.circle(x, y, 0.45 * S, fill=BLUE_BG)
    mono = TextStyle(mono=True, color=INK)
    c.text(x1, y - PAD / 2 - 14, "1", mono)
    c.text(x2, y - PAD / 2 - 14, "2", mono)


def draw() -> str:
    c = Canvas(640, 400)
    title = TextStyle(anchor="start", color=MUTE)
    mono = TextStyle(mono=True, size=SMALL_SIZE, anchor="start", color=BLUE)
    # Arriba: la huella en su propio sistema de coordenadas.
    c.text(12, 18, "En la huella (LED_D5.0mm.kicad_mod)", title)
    ox, oy = 120.0, 96.0
    pads(c, ox, ox + 2.54 * S, oy)
    axes(c, ox, oy, "(0, 0)")
    c.text(ox + 4.2 * S, oy - 18, "pad 1: (at 0 0)", mono)
    c.text(ox + 4.2 * S, oy + 6, "pad 2: (at 2.54 0)", mono)
    c.line([(12, 200), (628, 200)], color=MUTE, dashed=True)
    # Abajo: la misma huella colocada en la placa, girada 180°.
    c.text(12, 222, "En la placa (led-demo.kicad_pcb): (at 124 108.73 180)", title)
    bx, by = 330.0, 300.0
    pads(c, bx, bx - 2.54 * S, by)
    c.circle(bx, by, 4, fill=INK)
    c.text(bx + 40, by - 50, "origen de la huella: (124, 108,73)", mono)
    c.text(bx - 2.54 * S - 40, by - 50, "pad 2: (121,46, 108,73)", TextStyle(
        mono=True, size=SMALL_SIZE, anchor="end", color=BLUE))
    c.path(f"M {bx + 60} {by} A 60 60 0 0 1 {bx - 60} {by}", stroke=MUTE)
    c.arrow([(bx - 54, by + 22), (bx - 60, by + 2)], color=MUTE)
    c.text(bx, by + 78, "giro de 180°: (2,54, 0) pasa a (\N{MINUS SIGN}2,54, 0)", TextStyle(
        size=SMALL_SIZE, color=MUTE))
    return c.render()
