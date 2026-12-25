"""Capítulo 21: un periodo de muestreo del lazo digital, en el tiempo."""

from figures.style import ACCENT, BLUE, INK, MUTE, SMALL_SIZE, WARM
from figures.svg import Canvas, TextStyle

X0 = 120
SCALE = 9.0                      # píxeles por microsegundo
ROW_H = 28
ROWS = {"OC1A (PB1)": 40, "ISR Timer1": 100, "ADC": 160, "Bucle principal": 220}

MU = "\N{MICRO SIGN}"


def x(t_us: float) -> float:
    return X0 + t_us * SCALE


def draw() -> str:
    c = Canvas(680, 360)
    label = TextStyle(anchor="end")
    small = TextStyle(size=SMALL_SIZE, color=MUTE)
    for name, y in ROWS.items():
        c.text(X0 - 10, y + ROW_H / 2, name, label)
    # OC1A: en alto 4,4 microsegundos al principio de cada periodo de 10 microsegundos.
    y_hi, y_lo = ROWS["OC1A (PB1)"], ROWS["OC1A (PB1)"] + ROW_H
    wave = [(x(0), y_lo)]
    for k in range(6):
        t = 10 * k
        wave += [(x(t), y_lo), (x(t), y_hi), (x(t + 4.4), y_hi), (x(t + 4.4), y_lo)]
    wave.append((x(60), y_lo))
    c.line(wave, color=BLUE)
    # La interrupción del Timer1 al final de cada periodo (desbordamiento en TOP).
    y_isr = ROWS["ISR Timer1"]
    for k in range(6):
        c.rect(x(10 * k) - 0.5, y_isr + 4, 2.2 * SCALE, ROW_H - 8, tone=WARM, radius=2)
    c.text(x(0) + 10, y_isr - 8, "arranca el ADC", small)
    c.text(x(50), y_isr - 8, "lee u, escribe OCR1A", small)
    # La conversión: retiene a los 3 microsegundos y acaba a los 26 microsegundos.
    y_adc = ROWS["ADC"]
    c.rect(x(0.5), y_adc, (26 - 0.5) * SCALE, ROW_H, tone=ACCENT, radius=3)
    c.text(x(15), y_adc + ROW_H / 2, "conversión: 13 ciclos a 500 kHz", TextStyle(size=SMALL_SIZE))
    c.line([(x(3), y_adc - 6), (x(3), y_adc + ROW_H + 6)], color=INK, dashed=True)
    c.text(x(3), y_adc + ROW_H + 16, f"retiene (3 {MU}s)", small)
    c.text(x(26), y_adc + ROW_H + 16, f"ISR del ADC (26 {MU}s)", small)
    # El PID en el bucle principal.
    y_pid = ROWS["Bucle principal"]
    c.rect(x(26.5), y_pid, 12 * SCALE, ROW_H, tone=WARM, radius=3)
    c.text(x(32.5), y_pid + ROW_H / 2, "PID", TextStyle(size=SMALL_SIZE, weight="600"))
    c.text(x(32.5), y_pid + ROW_H + 14, f"unos 12 {MU}s", small)
    # Eje de tiempos.
    y_axis = 290
    c.line([(x(0), y_axis), (x(60), y_axis)], color=MUTE)
    for t in range(0, 61, 10):
        c.line([(x(t), y_axis - 4), (x(t), y_axis + 4)], color=MUTE)
        c.text(x(t), y_axis + 14, f"{t}", small)
    c.text(X0 - 10, y_axis + 14, f"t ({MU}s)", TextStyle(size=SMALL_SIZE, color=MUTE, anchor="end"))
    # El retardo: de la retención a la carga de OCR1A al empezar el periodo siguiente.
    y_del = 336
    c.arrow([(x(3), y_del), (x(60), y_del)], color=BLUE, start=True)
    delay = f"retardo: unos 56 {MU}s hasta que cambia el ciclo de trabajo"
    c.text(x(31.5), y_del - 10, delay, small)
    c.line([(x(60), y_hi - 6), (x(60), y_axis - 6)], color=BLUE, dashed=True)
    c.line([(x(60), y_axis + 24), (x(60), y_del)], color=BLUE, dashed=True)
    blue_end = TextStyle(size=SMALL_SIZE, color=BLUE, anchor="end")
    c.text(x(60) - 6, y_hi - 14, "carga OCR1A", blue_end)
    return c.render()
