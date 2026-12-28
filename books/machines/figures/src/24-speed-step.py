"""Capítulo 24: escalón de velocidad y de carga del accionamiento FOC simulado."""

import math

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, MUTE
from figures.svg import Canvas

P, RS, LS, LAM, J, B = 7, 5.0, 1.5e-3, 0.0045, 3e-6, 1e-5
KT = 1.5 * P * LAM
VMAX = 12 / math.sqrt(3)
TS, DT, TICS, CADA_W = 100e-6, 1e-6, 100, 10
WC, WCW = 2 * math.pi * 500, 2 * math.pi * 30
KP_I, KI_I = LS * WC, RS * WC
KP_W = J * WCW / KT
KI_W = KP_W / (4 / WCW)
I_MAX = 1.0
W_REF, K_STEP = 100.0, 100
LOAD, K_LOAD = 0.02, 1500


def run(periods: int) -> list[tuple[float, float, float, float]]:
    """(tiempo en ms, i_d, i_q, w_m) al principio de cada periodo; el algoritmo del capítulo."""
    i_d = i_q = int_d = int_q = int_w = iq_ref = w = 0.0
    v_ap = (0.0, 0.0)
    out = []
    for k in range(periods):
        we = P * w
        if k % CADA_W == 0:
            e = (W_REF if k >= K_STEP else 0.0) - w
            u = KP_W * e + int_w
            if abs(u) > I_MAX:
                u = math.copysign(I_MAX, u)
            else:
                int_w += KI_W * TS * CADA_W * e
            iq_ref = u
        e_d, e_q = -i_d, iq_ref - i_q
        v_d = KP_I * e_d + int_d - we * LS * i_q
        v_q = KP_I * e_q + int_q + we * LAM + we * LS * i_d
        mod = math.hypot(v_d, v_q)
        if mod > VMAX:
            v_d, v_q = v_d * VMAX / mod, v_q * VMAX / mod
        else:
            int_d += KI_I * TS * e_d
            int_q += KI_I * TS * e_q
        out.append((k * TS * 1e3, i_d, i_q, w))
        load = LOAD if k >= K_LOAD else 0.0
        for _ in range(TICS):
            we = P * w
            di_d = (v_ap[0] - RS * i_d + we * LS * i_q) / LS
            di_q = (v_ap[1] - RS * i_q - we * (LS * i_d + LAM)) / LS
            w += (KT * i_q - B * w - load) / J * DT
            i_d += di_d * DT
            i_q += di_q * DT
        v_ap = (v_d, v_q)
    return out


def draw() -> str:
    data = run(3000)[::5]
    c = Canvas(640, 520)
    x_ticks = ticks(range(0, 301, 50), unit="ms")
    speed = Plot(70, 40, 530, 170, (0, 300), (0, 120))
    speed.frame(c, x_ticks, ticks(range(0, 121, 20)), "", "velocidad (rad/s)", tick_gap=14)
    speed.curve(c, [(0, 0), (10, 0), (10, 100), (300, 100)], color=MUTE, dashed=True)
    speed.curve(c, [(t, w) for t, _, _, w in data], color=BLUE)
    speed.label(c, 60, 112, "109 rad/s", BLUE)
    speed.label(c, 185, 66, "carga: baja a 72", BLUE)
    speed.label(c, 255, 92, "consigna", MUTE)
    amps = Plot(70, 290, 530, 170, (0, 300), (-0.2, 1.2))
    amps.frame(c, x_ticks, ticks((-0.2, 0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2), digits=1), "tiempo",
               "corriente (A)")
    amps.curve(c, [(t, iq) for t, _, iq, _ in data], color=BLUE)
    amps.curve(c, [(t, i_d) for t, i_d, _, _ in data], color=INK)
    amps.label(c, 45, 1.1, "iq en el límite", BLUE)
    amps.label(c, 230, 0.55, "iq = 0,44 A", BLUE)
    amps.label(c, 100, -0.1, "id ≈ 0", INK)
    return c.render()
