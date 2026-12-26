"""Capítulo 15: colocación de la placa de referencia vista desde arriba."""

from figures.style import BLUE, BLUE_BG, INK, MUTE, SMALL_SIZE, THIN, YEL, YEL_BG, Tone
from figures.svg import Canvas, TextStyle

W, H = 660, 380
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
PART = Tone("var(--bg, #faf8f4)", INK)
LABEL = TextStyle(size=SMALL_SIZE, weight="600")


def part(c: Canvas, x: float, y: float, w: float, h: float, name: str) -> None:
    c.rect(x, y, w, h, tone=PART, radius=3)
    c.text(x + w / 2, y + h / 2, name, LABEL)


def pin_numbers(c: Canvas) -> None:
    c.text(296, 132, "1", TextStyle(anchor="end", size=SMALL_SIZE))
    c.text(296, 238, "8", TextStyle(anchor="end", size=SMALL_SIZE))
    c.text(446, 238, "17", TextStyle(anchor="start", size=SMALL_SIZE))
    c.text(446, 222, "18", TextStyle(anchor="start", size=SMALL_SIZE))
    c.text(412, 104, "29", SMALL)


def draw() -> str:
    c = Canvas(W, H)
    c.rect(20, 20, 620, 320, tone=Tone(BLUE_BG, BLUE), radius=10, width=THIN)
    c.text(32, 40, "plano de masa continuo en L2 bajo toda la placa",
           TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE))
    part(c, 20, 130, 50, 70, "J1")
    c.text(45, 214, "USB-C", SMALL)
    part(c, 130, 110, 80, 110, "CH340C")
    c.line([(70, 158), (130, 158)], color=YEL, width=3)
    c.line([(70, 170), (130, 170)], color=YEL, width=3)
    c.text(100, 146, "par D+/D\N{MINUS SIGN}", TextStyle(size=SMALL_SIZE, color=YEL))
    # ATmega: TQFP, patillas 1-8 a la izquierda (de arriba abajo)
    part(c, 300, 110, 140, 140, "ATmega328P")
    c.circle(312, 122, 4, fill=INK)
    pin_numbers(c)
    # Cristal junto a 7 y 8
    part(c, 238, 222, 40, 26, "Y1")
    part(c, 230, 262, 22, 16, "C1")
    part(c, 262, 262, 22, 16, "C2")
    c.line([(278, 230), (300, 230)], color=INK, width=THIN)
    c.line([(278, 240), (300, 240)], color=INK, width=THIN)
    # Desacoplo de 4/6 en el lado izquierdo
    part(c, 256, 140, 36, 18, "100n")
    part(c, 256, 172, 36, 18, "100n")
    # Reset y su diodo cerca de 29
    part(c, 380, 52, 40, 22, "10k")
    part(c, 426, 52, 30, 22, "D")
    part(c, 340, 52, 34, 22, "100n")
    c.text(398, 84, "reset junto a la patilla", SMALL)
    # Zona AVCC y LED
    c.rect(470, 190, 160, 70, tone=Tone(YEL_BG, YEL), radius=6, width=THIN, dashed=True)
    c.text(550, 206, "AVCC: filtro LC amortiguado", TextStyle(size=SMALL_SIZE, color=YEL))
    part(c, 480, 220, 34, 22, "10\N{MICRO SIGN}H")
    part(c, 524, 220, 34, 22, "100n")
    part(c, 568, 220, 50, 22, "10Ω+1\N{MICRO SIGN}")
    part(c, 520, 290, 40, 22, "LED")
    part(c, 470, 290, 40, 22, "1k")
    c.line([(440, 244), (455, 244), (455, 301), (470, 301)], color=INK, width=THIN)
    right = TextStyle(anchor="end", size=SMALL_SIZE, color=MUTE)
    c.text(626, 326, "la pista del LED baja, lejos de AVCC", right)
    # ISP
    part(c, 330, 266, 70, 36, "ISP 2\N{MULTIPLICATION SIGN}3")
    c.text(365, 316, "MOSI 15, MISO 16, SCK 17", SMALL)
    c.text(160, 300, "cristal en la esquina de", SMALL)
    c.text(160, 316, "XTAL1/XTAL2, sin pistas debajo", SMALL)
    return c.render()
