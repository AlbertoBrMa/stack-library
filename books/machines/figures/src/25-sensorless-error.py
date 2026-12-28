"""Capítulo 25: error de ángulo del observador de fcem con PLL frente a la velocidad."""

import math

from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, BLUE_BG, MUTE, YEL, Tone
from figures.svg import Canvas

RS, LQ, LAM, TS = 5.0, 1.5e-3, 0.0045, 50e-6
W_MAX = 1300
SPEEDS = (8, 10, 12, 15, 20, 30, 50, 80, 120, 200, 300, 500, 800, 1300)


def sign(x: float) -> int:
    return (x > 0) - (x < 0)


def observe(we: float, offset: float = 0.0, dv: float = 0.0, iq: float = 0.3) -> float:
    wo = 2000.0
    k1, k2 = 2 * wo - RS / LQ, LQ * wo * wo
    kp, ki = 140.0, 1e4
    ia_e = ib_e = ea = eb = th_e = 0.0
    w_e = integral = we
    t_fin = max(0.4, 6 * 2 * math.pi / we + 0.3)
    worst = 0.0
    for k in range(round(t_fin / TS)):
        th = we * k * TS
        ia, ib = -iq * math.sin(th), iq * math.cos(th)
        va = RS * ia - LQ * iq * we * math.cos(th) - LAM * we * math.sin(th)
        vb = RS * ib - LQ * iq * we * math.sin(th) + LAM * we * math.cos(th)
        if dv:
            f3 = [dv * sign(x) for x in (ia, -ia / 2 + 0.866025 * ib, -ia / 2 - 0.866025 * ib)]
            va += (2 * f3[0] - f3[1] - f3[2]) / 3
            vb += (f3[1] - f3[2]) / math.sqrt(3)
        xa, xb = ia + offset - ia_e, ib - ib_e
        ia_e += TS * ((va - RS * ia_e - ea) / LQ + k1 * xa)
        ib_e += TS * ((vb - RS * ib_e - eb) / LQ + k1 * xb)
        c, s = math.cos(w_e * TS), math.sin(w_e * TS)
        ea, eb = c * ea - s * eb - TS * k2 * xa, s * ea + c * eb - TS * k2 * xb
        error = (-ea * math.cos(th_e) - eb * math.sin(th_e)) / (math.hypot(ea, eb) or 1e-9)
        integral += ki * error * TS
        w_e = kp * error + integral
        th_e += w_e * TS
        if k * TS > t_fin - 2 * math.pi / we:
            worst = max(worst, abs(math.remainder(th + 2 * we * TS - th_e, 2 * math.pi)))
    return math.degrees(worst)


def estimate(we: float) -> float:
    ratio = 0.05 / (LAM * we)
    return 90.0 if ratio >= 1 else math.degrees(math.asin(ratio))


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(70, 40, 530, 270, (5, 1300), (0, 90), x_log=True)
    c.rect(ax.x(5), ax.top, ax.x(30) - ax.x(5), ax.height, tone=Tone(BLUE_BG, BLUE_BG),
           radius=0, width=0)
    xt = [(v, decimal(v)) for v in (5, 10, 20, 50, 100, 200, 500, 1000)]
    ax.frame(c, xt, ticks(range(0, 91, 15), unit="°"),
             "velocidad eléctrica ωe (rad/s)", "peor error de ángulo")
    ax.function(c, estimate, [5 * 1.03**k for k in range(190) if 5 * 1.03**k <= W_MAX],
                color=MUTE, dashed=True)
    ax.curve(c, [(w, min(observe(w, offset=0.01), 90.0)) for w in SPEEDS], color=YEL)
    ax.curve(c, [(w, min(observe(w, dv=0.1), 90.0)) for w in SPEEDS], color=BLUE)
    ax.label(c, 30, 60, "10 mA de desplazamiento en i\N{GREEK SMALL LETTER ALPHA}", YEL)
    ax.label(c, 60, 30, "0,1 V de tiempos muertos", BLUE)
    ax.label(c, 150, 12, "arcsen(0,05 V / (λm·ωe))", MUTE)
    ax.note(c, 5.6, 84, "a ciegas", color=BLUE)
    ax.note(c, 12.5, 86, "se desengancha", color=YEL)
    return c.render()
