"""Capítulo 25: la cascada de tres lazos del motor, uno dentro de otro, y las prealimentaciones."""

from figures.blocks import BlockDiagram
from figures.style import ACCENT, MUTE, MUTED, PLAIN, WARM

DOT = "\N{MIDDLE DOT}"
OMEGA = "\N{GREEK SMALL LETTER OMEGA}"


def draw() -> str:
    d = BlockDiagram(680, 390)
    prof = d.box(14, 8, 130, 46, "Perfil", ["trapezoidal"], tone=WARM)
    d.group(10, 80, 660, 298, "", tone=MUTED)
    d.group(130, 110, 535, 232, "", tone=PLAIN)
    d.group(262, 136, 398, 166, "", tone=ACCENT)
    d.label(662, 98, "lazo de posición: 5 Hz", anchor="end", weight="700")
    d.label(657, 126, "lazo de velocidad: 30 Hz", anchor="end", weight="700")
    d.label(652, 152, "lazo de corriente: 500 Hz", anchor="end", weight="700")
    pos = d.box(24, 160, 90, 50, "P", ["posición"])
    vel = d.box(144, 160, 104, 50, "PI", ["velocidad"])
    cur = d.box(276, 160, 104, 50, "PI", [f"corriente + k{DOT}{OMEGA}"])
    bridge = d.box(398, 160, 100, 50, "Puente H", ["d" + DOT + "12 V"])
    motor = d.box(516, 160, 132, 50, "Motor", ["con encoder"], tone=WARM)
    d.arrow(pos.right(), vel.left())
    d.arrow(vel.right(), cur.left())
    d.arrow(cur.right(), bridge.left())
    d.arrow(bridge.right(), motor.left())
    d.label(126, 228, f"{OMEGA}ref", anchor="end", mono=True)
    d.label(258, 228, "iref", anchor="end", mono=True)
    d.arrow(motor.bottom(0.3), (556, 286), (328, 286), cur.bottom())
    d.label(440, 276, "i: shunt", color=MUTE)
    d.arrow(motor.bottom(0.75), (615, 324), (196, 324), vel.bottom())
    d.label(400, 314, f"{OMEGA}: diferencias del encoder", color=MUTE)
    d.arrow(motor.right(), (660, 185), (660, 362), (69, 362), pos.bottom())
    d.label(360, 352, "posición: cuentas del encoder", color=MUTE)
    d.arrow(prof.bottom(0.4), (66, 160))
    d.arrow(prof.right(0.35), (196, 24), vel.top(), dashed=True, color=MUTE)
    d.arrow(prof.right(0.75), (328, 42), cur.top(), dashed=True, color=MUTE)
    d.label(206, 18, "velocidad del perfil", anchor="start", color=MUTE)
    d.label(338, 64, f"(J{DOT}a + Tf)/k", anchor="start", color=MUTE)
    return d.svg()
