"""Capítulo 23: atenuación del coaxial de referencia calculada desde los campos frente a la hoja."""

from figures.em_model_coax import DATASHEET_DB_100FT, FT_PER_100
from figures.em_model_waves_coax import loss_db_per_100m
from figures.em_waves import frequency_ticks
from figures.plot_axes import Plot, logspace, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

F_RANGE = (1e6, 1e9)
DB_RANGE = (0.1, 100.0)
DB_TICKS = (0.1, 0.3, 1, 3, 10, 30, 100)
POINT_R = 4.0
METRES_PER_100 = 100.0


def draw() -> str:
    c = Canvas(640, 360)
    p = Plot(70, 30, 520, 260, F_RANGE, DB_RANGE, x_log=True, y_log=True)
    p.frame(c, frequency_ticks(*F_RANGE), ticks(DB_TICKS), "frecuencia",
            "atenuación (dB/100 m)", x_grid=True, tick_gap=18, y_label_at=(-50, -16))
    fs = logspace(*F_RANGE, 200)
    losses = [(f, *loss_db_per_100m(f)) for f in fs]
    p.curve(c, [(f, d) for f, _, d in losses if d >= DB_RANGE[0]], color=MUTE, dashed=True)
    p.curve(c, [(f, conductor) for f, conductor, _ in losses], color=BLUE)
    p.curve(c, [(f, conductor + dielectric) for f, conductor, dielectric in losses], color=INK)
    for f, db_100ft in DATASHEET_DB_100FT:
        c.circle(*p.px(f, db_100ft / FT_PER_100 * METRES_PER_100), POINT_R, fill=YEL, stroke=INK)
    p.label(c, 2.5e8, 11, "cobre", color=BLUE)
    p.label(c, 3.5e8, 0.6, "dieléctrico", color=MUTE)
    p.label(c, 1.1e8, 40, "total", color=INK)
    p.label(c, 1.5e7, 12, "hoja de datos", color=YEL)
    p.note(c, 1.2e6, 60, "RG-58, Belden 8240", color=MUTE)
    p.note(c, 1.2e6, 40, "tan δ del polietileno supuesta: 3·10⁻⁴", color=MUTE)
    return c.render()
