"""Capítulo 28: P, NP, NP-completos y NP-difíciles, suponiendo P distinto de NP."""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle, num

NOTE = TextStyle(size=SMALL_SIZE, color=MUTE)


def ellipse(c: Canvas, cx: float, cy: float, rx: float, ry: float, tone: Tone) -> None:
    c.parts.append(f'<ellipse cx="{num(cx)}" cy="{num(cy)}" rx="{num(rx)}" ry="{num(ry)}"'
                   f' fill="{tone.fill}" stroke="{tone.stroke}" stroke-width="1.5"/>')


def lines(c: Canvas, x: float, y: float, texts: list[str], style: TextStyle) -> None:
    for i, text in enumerate(texts):
        c.text(x, y + i * 17, text, style)


def draw() -> str:
    c = Canvas(650, 400)
    c.rect(345, 110, 295, 165, tone=Tone("none", MUTE), radius=20, dashed=True)
    ellipse(c, 250, 190, 235, 150, Tone("none", INK))
    ellipse(c, 150, 190, 105, 90, Tone(BLUE_BG, BLUE))
    c.rect(345, 110, 145, 165, tone=Tone(YEL_BG, YEL), radius=20)
    c.text(150, 128, "P", TextStyle(weight="600", color=BLUE))
    lines(c, 150, 160, ["ordenar", "caminos mínimos", "LCS", "árbol de expansión"], NOTE)
    c.text(95, 64, "NP", TextStyle(weight="600"))
    c.text(417, 130, "NP-completos", TextStyle(weight="600", color=YEL))
    lines(c, 417, 160, ["SAT, 3-SAT", "coloreado", "mochila", "(decisión)",
                        "viajante (decisión)"], NOTE)
    c.text(565, 130, "NP-difíciles", TextStyle(weight="600", color=MUTE))
    lines(c, 565, 165, ["viajante", "(optimización)", "", "parada", "(sin algoritmo)"], NOTE)
    c.text(320, 380, "si P = NP, P, NP y los NP-completos coincidirían", NOTE)
    return c.render()
