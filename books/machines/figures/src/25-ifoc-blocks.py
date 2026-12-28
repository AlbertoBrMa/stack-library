"""Capítulo 25: diagrama de bloques del FOC indirecto del motor de inducción."""

from figures.blocks import BlockDiagram, Box
from figures.mach_foc import adder
from figures.style import ACCENT, INK, PLAIN, WARM


def draw() -> str:
    d = BlockDiagram(680, 400)
    c = d.canvas
    d.label(14, 54, "ωm*", anchor="start", color=INK, size=14)
    adder(c, (70, 70), ("+", "\N{MINUS SIGN}"))
    d.arrow((20, 70), (56, 70))
    vel = d.box(100, 48, 80, 44, "PI ω", tone=PLAIN)
    d.arrow((84, 70), vel.left())
    kt = d.box(205, 48, 95, 44, "÷ 1,5·p·", ["(Lm/Lr)·ψr*"], tone=PLAIN)
    d.arrow(vel.right(), kt.left())
    d.label(192, 40, "T*", color=INK)
    flux = d.box(205, 120, 95, 44, "ψr* / Lm", tone=PLAIN)
    d.label(150, 130, "ψr*", color=INK, size=14)
    d.arrow((130, 142), flux.left())
    cur = d.box(340, 40, 100, 130, "PI de", ["corriente", "d y q", "(capítulo 24)"], tone=ACCENT)
    d.arrow(kt.right(), (340, 70))
    d.label(318, 60, "isq*", color=INK)
    d.arrow(flux.right(), (340, 142))
    d.label(318, 132, "isd*", color=INK)
    ab = "v\N{GREEK SMALL LETTER ALPHA}, v\N{GREEK SMALL LETTER BETA}"
    park = d.box(470, 60, 80, 90, "Park⁻¹", ["vd, vq →", ab], tone=PLAIN)
    d.arrow((440, 105), park.left())
    inv = d.box(575, 60, 85, 90, "PWM e", ["inversor"], tone=PLAIN)
    d.arrow(park.right(), inv.left())
    motor = d.box(575, 200, 85, 60, "motor", ["+ encoder"], tone=PLAIN)
    d.arrow(inv.bottom(), motor.top())
    meas = d.box(340, 205, 100, 50, "Clarke", ["y Park"], tone=PLAIN)
    d.arrow((575, 230), meas.right())
    d.label(508, 218, "ia, ib, ic", color=INK)
    d.arrow(meas.top(), cur.bottom())
    d.label(420, 190, "isd, isq", color=INK)
    bottom(d, park, meas, motor)
    return d.svg()


def bottom(d: BlockDiagram, park: Box, meas: Box, motor: Box) -> None:
    c = d.canvas
    ang = d.box(130, 295, 230, 64, "ángulo del flujo",
                ["ωsl* = isq* / (τr·isd*)", "θe = ∫(p·ωm + ωsl*) dt"], tone=WARM)
    d.line(motor.bottom(), (617, 385), (70, 385))
    d.arrow((70, 385), (70, 84))
    c.circle(245, 385, 3, fill=INK)
    d.arrow((245, 385), ang.bottom())
    d.label(470, 375, "ωm del encoder", color=INK)
    d.line(ang.right(), (510, 327))
    d.arrow((510, 327), park.bottom(0.5))
    c.circle(390, 327, 3, fill=INK)
    d.arrow((390, 327), meas.bottom(0.5))
    d.label(380, 312, "θe", color=INK, anchor="end")
    d.label(522, 300, "θe", color=INK, anchor="start")
