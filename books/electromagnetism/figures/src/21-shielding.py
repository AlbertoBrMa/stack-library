"""Capítulo 21: eficacia de una lámina de aluminio de 0,5 mm frente a una onda plana y a un campo
magnético cercano, comparada con una ranura de 10 cm."""

from figures.em_model_waves import (
    SIGMA_AL,
    absorption_db,
    shielding_db,
    slot_db,
    zw_magnetic,
)
from figures.em_waves import frequency_ticks
from figures.plot_axes import Plot, logspace, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

THICKNESS = 0.5e-3            # m
SOURCE_DISTANCE = 0.1         # m, fuente magnética a 10 cm
SLOT = 0.10                   # m, ranura de 10 cm
F_RANGE = (10.0, 1e9)
SE_TOP = 200.0


def draw() -> str:
    c = Canvas(640, 360)
    p = Plot(70, 30, 520, 260, F_RANGE, (0, SE_TOP), x_log=True)
    p.frame(c, frequency_ticks(*F_RANGE), ticks(range(0, 201, 50)), "frecuencia",
            "eficacia de apantallamiento (dB)", x_grid=True, tick_gap=18, y_label_at=(-50, -16))
    fs = logspace(*F_RANGE, 300)
    p.curve(c, [(f, absorption_db(f, THICKNESS, SIGMA_AL)) for f in fs], color=MUTE, dashed=True)
    p.curve(c, [(f, shielding_db(f, THICKNESS, SIGMA_AL)) for f in fs], color=BLUE)
    p.curve(c, [(f, shielding_db(f, THICKNESS, SIGMA_AL, zw=zw_magnetic(f, SOURCE_DISTANCE)))
                for f in fs], color=YEL)
    p.curve(c, [(f, slot_db(f, SLOT)) for f in fs], color=INK, dashed=True)
    p.label(c, 1e3, 143, "onda plana", color=BLUE)
    p.label(c, 12, 62, "campo magnético a 10 cm", color=YEL)
    p.label(c, 1.6e7, 150, "solo absorción", color=MUTE)
    p.label(c, 3e3, 100, "ranura de 10 cm", color=INK)
    p.note(c, 12, 190, "lámina de aluminio de 0,5 mm", color=MUTE)
    return c.render()
