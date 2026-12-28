"""Capítulo 1: generación eléctrica de España en 2025 por tecnologías (Red Eléctrica)."""

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, YEL, Tone
from figures.svg import Canvas, TextStyle

# Porcentaje de la generación de 2025 sin autoconsumo (nota de prensa de Red Eléctrica del
# 11-3-2026); «resto» es lo que falta hasta el 100 %.
MIX = (("Eólica", 21.6, BLUE), ("Nuclear", 19.0, MUTE), ("Solar fotovoltaica", 18.4, BLUE),
       ("Ciclo combinado", 16.8, MUTE), ("Hidráulica", 12.4, BLUE), ("Resto", 11.8, YEL))
LEFT, TOP, ROW, BAR_H = 150.0, 20.0, 34.0, 20.0
PX_PER_PCT = 18.0


def draw() -> str:
    c = Canvas(620, TOP + ROW * len(MIX) + 40)
    for k, (name, pct, color) in enumerate(MIX):
        y = TOP + ROW * k
        c.text(LEFT - 10, y + BAR_H / 2, name, TextStyle(anchor="end"))
        c.rect(LEFT, y, pct * PX_PER_PCT, BAR_H, tone=Tone(color, color), radius=2)
        value = f"{pct:.1f} %".replace(".", ",")
        c.text(LEFT + pct * PX_PER_PCT + 8, y + BAR_H / 2, value,
               TextStyle(anchor="start", size=SMALL_SIZE, color=INK))
    note = "azul: renovable · gris: no renovable · amarillo: resto (mezcla de las dos)"
    c.text(LEFT, TOP + ROW * len(MIX) + 16, note,
           TextStyle(anchor="start", size=SMALL_SIZE, color=MUTE))
    return c.render()
