"""Capítulo 24: diagrama de bloques del control vectorial del PMSM de referencia."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, INK, MUTE, MUTED, PLAIN, WARM

OMEGA = "\N{GREEK SMALL LETTER OMEGA}"
THETA = "\N{GREEK SMALL LETTER THETA}"
ALPHA_BETA = "v\N{GREEK SMALL LETTER ALPHA}, v\N{GREEK SMALL LETTER BETA}"


def draw() -> str:
    d = BlockDiagram(680, 400)
    c = d.canvas
    d.group(118, 14, 360, 196, "", tone=MUTED)
    d.label(470, 30, "cada 100 \N{MICRO SIGN}s", anchor="end", weight="700")
    d.label(14, 52, f"{OMEGA}m*", anchor="start", color=INK)
    vel = d.box(14, 62, 86, 48, "PI", ["velocidad"], tone=PLAIN)
    d.label(57, 128, "cada 1 ms", color=MUTE)
    pid = d.box(170, 120, 96, 48, "PI d", ["id* = 0"], tone=ACCENT)
    piq = d.box(170, 48, 96, 48, "PI q", ["iq*"], tone=ACCENT)
    d.arrow(vel.right(), piq.left())
    d.label(140, 76, "iq*", color=INK)
    dec = d.box(290, 148, 90, 52, "desacoplo", [f"{OMEGA}e·L·i, {OMEGA}e·λm"], tone=WARM)
    park = d.box(390, 60, 80, 90, "Park⁻¹", ["vd, vq →", ALPHA_BETA], tone=PLAIN)
    d.arrow(piq.right(), (390, 72))
    d.arrow(pid.right(), (390, 138))
    d.arrow(dec.right(), (410, 166), (410, 150), dashed=True, color=MUTE)
    pwm = d.box(500, 60, 80, 90, "SVPWM", ["inversor", "(cap. 21)"], tone=PLAIN)
    d.arrow(park.right(), pwm.left())
    motor = d.box(500, 230, 160, 60, "PMSM", ["7 pares + encoder"], tone=WARM)
    d.arrow(pwm.bottom(), (540, 230))
    meas = d.box(290, 240, 110, 48, "Clarke", ["y Park"], tone=PLAIN)
    d.arrow((500, 264), meas.right())
    d.label(450, 256, "ia, ib", color=INK)
    d.line(meas.left(), (218, 264))
    d.arrow((218, 264), pid.bottom())
    c.circle(218, 190, 3, fill=INK)
    d.line((218, 190), (150, 190), (150, 106))
    d.arrow((150, 106), (218, 106), piq.bottom())
    d.label(226, 226, "id, iq", anchor="start", color=INK)
    d.line(motor.bottom(0.6), (596, 360), (57, 360))
    d.arrow((57, 360), vel.bottom())
    d.label(300, 350, f"{OMEGA}m: diferencias del encoder", color=MUTE)
    d.line(motor.bottom(0.25), (540, 326), (430, 326))
    d.arrow((430, 326), (430, 150))
    c.circle(430, 326, 3, fill=INK)
    d.arrow((430, 326), (345, 326), meas.bottom())
    d.label(438, 316, f"{THETA}e = 7·{THETA}m \N{MINUS SIGN} desfase", anchor="start", color=INK)
    return d.svg()
