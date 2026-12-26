"""Capítulo 7: medida de corriente con la masa compartida y con conexión Kelvin."""

from figures.style import BLUE, MUTE, SMALL_SIZE, THIN, YEL, Tone
from figures.svg import Canvas, TextStyle

W = 640
VIEW = 200
POWER = 10.0
SENSE = 2.0
PART = Tone("var(--bg, #faf8f4)", "var(--ink, #1c1f24)")
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
LEFT = TextStyle(anchor="start", size=SMALL_SIZE)


def common(c: Canvas, top: float, title: str) -> tuple[float, float]:
    """Pistas de potencia, resistencia, conector y ADC; devuelve la y de las pistas y la del ADC."""
    c.text(20, top + 14, title, TextStyle(anchor="start", weight="600"))
    y = top + 90
    c.line([(40, y), (220, y)], color=YEL, width=POWER)
    c.line([(300, y), (520, y)], color=YEL, width=POWER)
    c.line([(400, top + 40), (400, y)], color=YEL, width=POWER)
    c.text(40, y - 18, "del motor (1 A)", LEFT)
    c.text(408, top + 44, "de otra carga (0,5 A)", LEFT)
    c.rect(210, y - 16, 22, 32, tone=Tone(YEL, YEL), radius=2)
    c.rect(288, y - 16, 22, 32, tone=Tone(YEL, YEL), radius=2)
    c.rect(228, y - 10, 64, 20, tone=PART, radius=2)
    c.text(260, y + 26, "Rshunt", TextStyle(size=SMALL_SIZE, weight="600"))
    c.rect(520, y - 22, 70, 44, tone=PART, radius=4)
    c.text(555, y, "masa", TextStyle(size=SMALL_SIZE))
    c.text(555, y + 36, "conector", SMALL)
    adc_y = top + 170
    c.rect(150, adc_y - 18, 60, 36, tone=PART, radius=4)
    c.text(180, adc_y, "ADC", TextStyle(size=SMALL_SIZE, weight="600"))
    return y, adc_y


def bad(c: Canvas, top: float) -> None:
    y, adc_y = common(c, top, "Mal: la masa del ADC se toma en el conector")
    c.line([(221, y + 16), (221, adc_y - 8), (210, adc_y - 8)], color=BLUE, width=SENSE)
    c.line([(555, y + 22), (555, adc_y + 8), (210, adc_y + 8)], color=BLUE, width=SENSE)
    c.line([(312, y + 9), (312, y + 13), (518, y + 13), (518, y + 9)], color=MUTE, width=THIN)
    c.text(415, y + 26, "tramo compartido (9,8 m\N{OHM SIGN})", SMALL)


def good(c: Canvas, top: float) -> None:
    y, adc_y = common(c, top, "Bien: conexión Kelvin desde las almohadillas")
    c.line([(225, y + 14), (225, adc_y - 8), (210, adc_y - 8)], color=BLUE, width=SENSE)
    c.line([(294, y + 14), (294, adc_y + 8), (210, adc_y + 8)], color=BLUE, width=SENSE)
    c.text(
        310,
        adc_y + 24,
        "por estas dos pistas no pasa la corriente del motor",
        TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE),
    )


def draw() -> str:
    c = Canvas(W, 2 * VIEW + 10)
    bad(c, 0)
    good(c, VIEW + 10)
    c.line([(20, VIEW + 4), (W - 20, VIEW + 4)], color=MUTE, width=THIN, dashed=True)
    return c.render()
