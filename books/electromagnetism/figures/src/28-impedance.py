"""Capítulo 28: R y X del dipolo frente a su longitud, por momentos y por la FEM inducida."""

from figures.em_model_radiation import induced_emf
from figures.em_model_radiation_mom import dipole
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

RADIUS = 0.001
SEGMENTS = 40
L_RANGE = (0.35, 0.65)
Z_RANGE = (-300.0, 400.0)
MOM_STEP = 0.025
THEORY_STEPS = 120
MARK_R = 3.5


def lengths(step: float) -> list[float]:
    lo, hi = L_RANGE
    count = round((hi - lo) / step)
    return [lo + (hi - lo) * i / count for i in range(count + 1)]


def draw() -> str:
    c = Canvas(640, 380)
    p = Plot(80, 40, 520, 270, L_RANGE, Z_RANGE)
    p.frame(c, ticks([0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65], 2),
            ticks([-300, -200, -100, 0, 100, 200, 300, 400], unit=" Ω"), "longitud L / λ",
            "impedancia de entrada", x_grid=True)
    fine = lengths((L_RANGE[1] - L_RANGE[0]) / THEORY_STEPS)
    theory = [(x, induced_emf(x, RADIUS)) for x in fine]
    p.curve(c, [(x, z.real) for x, z in theory], color=BLUE, dashed=True)
    p.curve(c, [(x, z.imag) for x, z in theory], color=YEL, dashed=True)
    for x in lengths(MOM_STEP):
        z, _ = dipole(x, RADIUS, SEGMENTS)
        c.circle(*p.px(x, z.real), MARK_R, fill=BLUE)
        c.circle(*p.px(x, z.imag), MARK_R, fill=YEL)
    p.label(c, 0.59, 60, "R", BLUE)
    p.label(c, 0.57, 300, "X", YEL)
    p.label(c, 0.355, 330, "puntos: momentos (a = λ/1000, 40 segmentos)", INK)
    p.label(c, 0.355, 285, "discontinua: FEM inducida (corriente senoidal)", INK)
    return c.render()
