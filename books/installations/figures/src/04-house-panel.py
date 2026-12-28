"""Capítulo 4: unifilar del cuadro de la vivienda de referencia (IGA, dos diferenciales, C1-C10)."""

from figures import grid_oneline as g
from figures import inst_symbols as s
from figures.inst_model_house import (
    CIRCUITS_PER_RCD,
    DI_LENGTH,
    HOUSE_CIRCUITS,
    HOUSE_IGA,
    RCD_SENSITIVITY_MA,
    rcd_groups,
)
from figures.plot_axes import decimal
from figures.style import INK, MUTE, SMALL_SIZE
from figures.svg import Canvas, TextStyle

STEP = 84.0                  # px entre circuitos
GROUP_GAP = 40.0             # px entre los dos grupos de cinco
LEFT = 60.0
WRAP = 13                    # caracteres por línea en los rótulos de los circuitos
NAME = TextStyle(size=SMALL_SIZE, weight="600", color=INK)
USE = TextStyle(size=SMALL_SIZE, color=MUTE)


def wrap(text: str) -> list[str]:
    lines: list[str] = []
    for word in text.split():
        if lines and len(lines[-1]) + 1 + len(word) <= WRAP:
            lines[-1] += f" {word}"
        else:
            lines.append(word)
    return lines


def draw() -> str:
    groups = rcd_groups()
    width = 2 * LEFT + len(HOUSE_CIRCUITS) * STEP + (len(groups) - 1) * GROUP_GAP - STEP
    c = Canvas(width, 290)
    x_main = width / 2
    g.feeder(c, (x_main, 10), (x_main, 60), f"derivación individual, {decimal(DI_LENGTH)} m")
    p = s.breaker(c, x_main, 60, f"IGA {HOUSE_IGA} A")
    bus_y = p[1] + 16
    c.line([p, (x_main, bus_y)])
    starts = [LEFT + k * (CIRCUITS_PER_RCD * STEP + GROUP_GAP) for k in range(len(groups))]
    centres = [x0 + (CIRCUITS_PER_RCD - 1) * STEP / 2 for x0 in starts]
    g.bus(c, centres[0], centres[-1], bus_y)
    for k, (x0, xc, group) in enumerate(zip(starts, centres, groups, strict=True)):
        q = s.rcd(c, xc, bus_y, f"ID{k + 1} {HOUSE_IGA} A {RCD_SENSITIVITY_MA} mA")
        sub_y = q[1] + 18
        c.line([q, (xc, sub_y)])
        g.bus(c, x0, x0 + (len(group) - 1) * STEP, sub_y)
        for j, circuit in enumerate(group):
            x = x0 + j * STEP
            r = s.breaker(c, x, sub_y)
            c.line([r, (x, r[1] + 12)])
            c.text(x, r[1] + 26, f"{circuit.name} {circuit.breaker} A", NAME)
            for n, line in enumerate(wrap(circuit.use)):
                c.text(x, r[1] + 44 + n * 16, line, USE)
    return c.render()
