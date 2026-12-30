"""Capítulo 13: SIR y SEIR con R0 = 3, las tres fracciones frente al tiempo."""

from typing import Final

from figures.calc_common import dot
from figures.calc_labels import legend
from figures.ode_model_ref import SIR_BETA, SIR_GAMMA, SIR_I0, sir
from figures.ode_phase_model import seir
from figures.ode_plot import rk4
from figures.plot_axes import Plot, ticks
from figures.style import BLUE, MUTE, THIN, YEL
from figures.svg import Canvas

AX: Final = Plot(70, 30, 560, 300, (0.0, 160.0), (0.0, 1.0))
STEP: Final = 0.05
STEPS: Final = 3200                  # 160 días
SIR_START: Final = (1 - SIR_I0, SIR_I0, 0.0)
SEIR_START: Final = (1 - SIR_I0, 0.0, SIR_I0, 0.0)


def draw() -> str:
    c = Canvas(660, 400)
    AX.frame(c, ticks((0, 40, 80, 120, 160)), ticks((0, 0.25, 0.5, 0.75, 1), digits=2),
             "tiempo (días)", "fracción de la población")
    threshold = SIR_GAMMA / SIR_BETA
    c.line([AX.px(0.0, threshold), AX.px(AX.x_range[1], threshold)], color=MUTE, width=THIN)
    AX.note(c, 122.0, threshold + 0.03, "S = 1/R0", color=MUTE)
    plain = rk4(sir, 0.0, SIR_START, STEP, STEPS)
    for k in range(3):
        AX.curve(c, [(t, y[k]) for t, y in plain], color=BLUE)
    latent = rk4(seir, 0.0, SEIR_START, STEP, STEPS)
    for k in (0, 2, 3):
        AX.curve(c, [(t, y[k]) for t, y in latent], color=YEL, dashed=True)
    for points, k, color in ((plain, 1, BLUE), (latent, 2, YEL)):
        t_peak, y_peak = max(((t, y[k]) for t, y in points), key=lambda p: p[1])
        dot(AX, c, t_peak, y_peak, color=color)
    AX.note(c, 6.0, 0.93, "S")
    AX.note(c, 150.0, 0.9, "R")
    AX.note(c, 41.0, 0.31, "I (SIR)", color=BLUE)
    AX.note(c, 95.0, 0.215, "I (SEIR)", color=YEL)
    legend(c, 420, 175, [("SIR", BLUE), ("SEIR, 5 días de latencia", YEL)], backdrop=True)
    return c.render()
