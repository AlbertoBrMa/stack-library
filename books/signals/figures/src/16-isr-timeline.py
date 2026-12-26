"""Capítulo 16: lo que pasa en un periodo de muestreo de 0,1 ms (interrupción, ADC, PWM y bucle)."""

from figures.plot_axes import Plot, ticks
from figures.style import ACCENT, BLUE, INK, MUTE, MUTED, SMALL_SIZE, WARM, YEL
from figures.svg import Canvas, TextStyle

LANES = ["Timer1", "interrupción", "ADC", "Timer2 (PWM)", "bucle principal"]
LANE_H = 40
TOP = 40
LEFT = 130
ISR_END = 542 / 16      # us: lo que roba la interrupción, medido en simavr
OCR_WRITE = 450 / 16    # us: cuando se escribe OCR2A
ADSC = 30 / 16          # us: cuando se pide la conversión
SAMPLE = 8 + 6          # us: siguiente flanco del reloj del ADC (hasta 4 us) + 1,5 ciclos de ADC
CONV_END = 8 + 52       # us: 13 ciclos de ADC desde el flanco de arranque


def lane_y(i: int) -> float:
    return TOP + LANE_H * i + LANE_H / 2


def draw() -> str:
    c = Canvas(680, TOP + LANE_H * len(LANES) + 64)
    ax = Plot(LEFT, TOP, 520, LANE_H * len(LANES), (0, 110), (0, len(LANES)))
    x_name = "tiempo desde la comparación del Timer1 (\N{MICRO SIGN}s)"
    ax.frame(c, ticks(range(0, 111, 10)), [], x_name, "", x_grid=True)
    name = TextStyle(anchor="end", size=SMALL_SIZE, color=INK)
    small = TextStyle(size=SMALL_SIZE, color=INK)
    for i, lane in enumerate(LANES):
        c.text(LEFT - 10, lane_y(i), lane, name)
    # Timer1: las dos comparaciones del periodo.
    for t in (0, 100):
        c.arrow([(ax.x(t), lane_y(0) + 12), (ax.x(t), lane_y(0) - 12)], color=BLUE)
    c.text(ax.x(50), lane_y(0), "OCR1A = 1599: cada 1600 ciclos", small)
    # La interrupción.
    y = lane_y(1)
    c.rect(ax.x(0), y - 13, ax.x(ISR_END) - ax.x(0), 26, tone=ACCENT, radius=3)
    c.text(ax.x(ISR_END / 2), y, "ADC → biquad → OCR2A", small)
    c.rect(ax.x(100), y - 13, ax.x(110) - ax.x(100), 26, tone=ACCENT, radius=3)
    # El ADC: espera al flanco, retiene, convierte.
    y = lane_y(2)
    c.arrow([(ax.x(ADSC), lane_y(1) + 13), (ax.x(ADSC), y - 13)], color=MUTE)
    c.rect(ax.x(8), y - 13, ax.x(CONV_END) - ax.x(8), 26, tone=WARM, radius=3)
    c.line([(ax.x(SAMPLE), y - 13), (ax.x(SAMPLE), y + 13)], color=YEL, width=2.5)
    c.text(ax.x(SAMPLE) + 4, y - 20, "retiene", TextStyle(anchor="start", size=SMALL_SIZE,
                                                          color=YEL))
    c.text(ax.x((SAMPLE + CONV_END) / 2) + 6, y, "convierte: 13 ciclos de ADC", small)
    c.arrow([(ax.x(CONV_END), y), (ax.x(100), lane_y(1) + 13)], color=MUTE, dashed=True)
    # Timer2: el OCR2A nuevo entra en el siguiente BOTTOM (cada 16 us).
    y = lane_y(3)
    for k in range(7):
        x = ax.x(k * 16 + 4)
        c.line([(x, y - 8), (x, y + 8)], color=MUTE)
    c.arrow([(ax.x(OCR_WRITE), lane_y(1) + 13), (ax.x(36), y - 8)], color=BLUE)
    note = "OCR2A nuevo: en el BOTTOM siguiente (cada 16 \N{MICRO SIGN}s)"
    c.backdrop(ax.x(40), y - 9, len(note) * SMALL_SIZE * 0.56, 18, radius=3)
    c.text(ax.x(40) + 4, y, note, TextStyle(anchor="start", size=SMALL_SIZE, color=INK))
    # Bucle principal: lo que queda.
    y = lane_y(4)
    c.rect(ax.x(ISR_END), y - 13, ax.x(100) - ax.x(ISR_END), 26, tone=MUTED, radius=3)
    c.text(ax.x((ISR_END + 100) / 2), y, "libre: unos 66 \N{MICRO SIGN}s de cada 100",
           TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
