"""Capítulo 7: el transformador con tomas como modelo en π, con su bloque de la Ybus."""

from figures.grid_lines import PiLabels, pi_section
from figures.style import ACCENT, INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

MINUS = "\N{MINUS SIGN}"

MONO = TextStyle(size=SMALL_SIZE, color=INK, mono=True, anchor="start")
NOTE = TextStyle(size=SMALL_SIZE, color=MUTE, anchor="start")


def draw() -> str:
    c = Canvas(600, 330)
    labels = PiLabels("y/t", f"y·(1 {MINUS} t)/t²", f"y·(t {MINUS} 1)/t", "i (alta)", "k (baja)")
    pi_section(c, 60, 540, 60, 110, labels, tone=ACCENT, shunt_inset=90)
    c.text(162, 162, "capacitiva si t > 1", NOTE)
    c.text(430, 162, "inductiva si t > 1", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    c.text(60, 230, "Bloque que aporta a la matriz de admitancias:", NOTE)
    rows = [("fila i:", "y/t²", f"{MINUS}y/t"), ("fila k:", f"{MINUS}y/t", "y")]
    for n, (name, a, b) in enumerate(rows):
        y = 262 + 26 * n
        c.text(60, y, name, NOTE)
        c.text(140, y, a, MONO)
        c.text(240, y, b, MONO)
    c.line([(130, 248), (126, 248), (126, 302), (130, 302)], color=INK)
    c.line([(290, 248), (294, 248), (294, 302), (290, 302)], color=INK)
    return c.render()
