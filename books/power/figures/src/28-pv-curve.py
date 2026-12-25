"""Capítulo 28: curvas corriente-tensión y potencia-tensión del panel de 10 W, de un diodo."""

import math

from figures.style import BLUE, INK, MUTE, SMALL_SIZE, THIN, YEL
from figures.svg import Canvas, TextStyle

X0, X1 = 70, 530  # 0 y 22 V
Y0, Y1 = 370, 80  # el cero y lo alto de los dos ejes
V_MAX, I_MAX, P_MAX = 22.0, 0.7, 11.0
ISC, VOC, RS = 0.61, 21.6, 1.27
A = 1.3 * 36 * 1.380649e-23 * 298.15 / 1.602176634e-19
I0 = ISC / (math.exp(VOC / A) - 1)
SMALL = TextStyle(size=SMALL_SIZE, color=MUTE)
I_ZERO = 1e-4  # por debajo, la curva ha llegado a la tensión en vacío


def current(v: float, sun: float) -> float:
    lo, hi = 0.0, ISC * sun
    for _ in range(50):
        i = (lo + hi) / 2
        if ISC * sun - I0 * (math.exp((v + i * RS) / A) - 1) - i > 0:
            lo = i
        else:
            hi = i
    return (lo + hi) / 2


def px(v: float, value: float, full: float) -> tuple[float, float]:
    return X0 + v / V_MAX * (X1 - X0), Y0 - value / full * (Y0 - Y1)


def axes(c: Canvas) -> None:
    for k in range(8):
        yy = px(0, 0.1 * k, I_MAX)[1]
        c.line([(X0, yy), (X1, yy)], color=MUTE, width=THIN, dashed=k > 0)
        c.text(
            X0 - 10,
            yy,
            f"{0.1 * k:.1f}".replace(".", ","),
            TextStyle(anchor="end", size=SMALL_SIZE, color=INK),
        )
    for k in range(0, 12, 2):
        yy = px(0, k, P_MAX)[1]
        c.text(X1 + 10, yy, str(k), TextStyle(anchor="start", size=SMALL_SIZE, color=BLUE))
    for k in range(0, 23, 2):
        xx = px(k, 0, 1)[0]
        c.line([(xx, Y0), (xx, Y0 + 5)], color=MUTE, width=THIN)
        c.text(xx, Y0 + 18, str(k), SMALL)
    c.line([(X0, Y0), (X0, Y1)], color=INK, width=THIN)
    c.line([(X1, Y0), (X1, Y1)], color=BLUE, width=THIN)
    c.text((X0 + X1) / 2, Y0 + 40, "tensión del panel (V)", SMALL)
    c.text(X0 - 50, 16, "corriente (A)", TextStyle(size=SMALL_SIZE, color=INK, anchor="start"))
    c.text(X1 + 40, 16, "potencia (W)", TextStyle(size=SMALL_SIZE, color=BLUE, anchor="end"))


def draw() -> str:
    c = Canvas(X1 + 120, Y0 + 52)
    axes(c)
    for sun, dashed in ((1.0, False), (0.5, True)):
        volts = [k / 100 for k in range(0, 2161)]
        amps = [current(v, sun) for v in volts]
        last = next(k for k, i in enumerate(amps) if i < I_ZERO)
        volts, amps = volts[: last + 1], amps[: last + 1]
        c.line(
            [px(v, i, I_MAX) for v, i in zip(volts, amps, strict=True)], color=INK, dashed=dashed
        )
        powers = [v * i for v, i in zip(volts, amps, strict=True)]
        c.line(
            [px(v, p, P_MAX) for v, p in zip(volts, powers, strict=True)], color=BLUE, dashed=dashed
        )
        p_best = max(powers)
        v_best = volts[powers.index(p_best)]
        xx, yy = px(v_best, p_best, P_MAX)
        c.circle(xx, yy, 4, fill=YEL)
        text = f"{p_best:.2f} W en {v_best:.2f} V".replace(".", ",")
        c.text(xx - 10, yy - 16, text, TextStyle(anchor="end", size=SMALL_SIZE, color=YEL))
        c.text(
            px(3, 0, 1)[0],
            px(0, ISC * sun, I_MAX)[1] - 12,
            "pleno sol" if sun == 1.0 else "medio sol",
            TextStyle(anchor="start", size=SMALL_SIZE),
        )
    y_note = Y1 - 14
    x_knee = px(17.6, 0, 1)[0]
    c.line([(x_knee, y_note - 8), (x_knee, y_note + 8)], color=MUTE, width=THIN)
    c.arrow([(x_knee - 6, y_note), (x_knee - 120, y_note)], color=MUTE, width=THIN)
    c.arrow([(x_knee + 6, y_note), (x_knee + 80, y_note)], color=MUTE, width=THIN)
    c.text(x_knee - 63, y_note - 16, "fuente de corriente", TextStyle(size=SMALL_SIZE, color=MUTE))
    c.text(x_knee + 43, y_note - 16, "de tensión", TextStyle(size=SMALL_SIZE, color=MUTE))
    return c.render()
