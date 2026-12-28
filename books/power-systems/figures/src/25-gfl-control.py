"""Capítulo 25: el control de un inversor que sigue a la red (grid-following)."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, BLUE, PLAIN, WARM

LX, LW = 30.0, 250.0          # columna de la potencia
RX, RW = 390.0, 220.0         # columna de las medidas
H = 64.0
BUS_Y = 610.0
MEAS_X = 630.0


def draw() -> str:
    d = BlockDiagram(680, 650)
    ref = d.box(LX, 14, LW, 76, "Consignas de corriente",
                ["id* = P*/vd,  ir* = Q*/vd", "(en un hueco, ir* = K·ΔU)", "límite |i| ≤ Imáx"])
    pi = d.box(LX, 120, LW, H, "Dos PI (ejes d y q)", ["Kp = L·ωc/ω0,  Ki = R·ωc"], tone=ACCENT)
    dec = d.box(LX, 220, LW, H, "Desacoplo",
                ["+ vd y vq medidas", "\N{MINUS SIGN} L·iq en d,  + L·id en q"])
    inv = d.box(LX, 320, LW, H, "Park inversa", ["ángulo del PLL + ω·Ts/2"])
    pwm = d.box(LX, 420, LW, H, "Modulación y semipuentes", ["la tensión pedida, promediada"])
    flt = d.box(LX, 510, LW, 56, "Filtro L y transformador", ["R + jX"], tone=PLAIN)
    for a, b in ((ref, pi), (pi, dec), (dec, inv), (inv, pwm), (pwm, flt)):
        d.arrow(a.bottom(), b.top())
    d.line(flt.bottom(), (flt.bottom()[0], BUS_Y))
    d.bus(LX, MEAS_X + 20, BUS_Y)
    d.label(LX, BUS_Y + 22, "punto de conexión: hacia la red", anchor="start")
    park = d.box(RX, 120, RW, H, "Clarke y Park", ["con el ángulo del PLL:", "vd, vq, id, iq"],
                 tone=WARM)
    pll = d.box(RX, 320, RW, H, "PLL",
                ["lleva vq a cero con un PI;", "da el ángulo y la frecuencia"], tone=WARM)
    d.line((MEAS_X, BUS_Y), (MEAS_X, park.center[1]))
    d.arrow((MEAS_X, park.center[1]), park.right())
    d.arrow((MEAS_X, pll.center[1]), pll.right())
    d.label(MEAS_X - 6, 470, "va, vb, vc, ia, ib, ic", anchor="end")
    d.arrow(park.left(0.3), pi.right(0.3))
    d.label((LX + LW + RX) / 2, park.left(0.3)[1] - 10, "id, iq")
    d.line(park.left(0.7), (350, park.left(0.7)[1]), (350, dec.right()[1]))
    d.arrow((350, dec.right()[1]), dec.right())
    d.label(356, dec.right()[1] - 14, "vd, vq", anchor="start")
    d.arrow(pll.left(), inv.right())
    d.label((LX + LW + RX) / 2, pll.left()[1] - 10, "ángulo", color=BLUE)
    d.arrow(pll.top(), park.bottom())
    d.label(pll.top()[0] + 8, 250, "ángulo", anchor="start", color=BLUE)
    return d.svg()
