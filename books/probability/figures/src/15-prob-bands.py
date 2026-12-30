"""Capítulo 15: residuos de la Pt100 con las bandas del 95 % de confianza y de predicción."""

from collections.abc import Callable
from functools import partial
from typing import Final

from figures.calc_common import dots
from figures.calc_labels import legend
from figures.inst_plot import fill_area
from figures.plot_axes import Plot, sample, ticks
from figures.prob_stat_ci_model import t_quantile
from figures.prob_stat_reg_model import DEGREE, band_halfwidth, reference_fit, reference_residuals
from figures.style import BLUE, BLUE_BG, INK, MUTE, YEL
from figures.svg import Canvas

AX: Final = Plot(80, 30, 520, 270, (0.0, 250.0), (-0.25, 0.25))
MEASURED_TOP: Final = 200.0
LEVEL: Final = 0.975
STEPS: Final = 125
SHADE_OPACITY: Final = 0.12


def _signed(f: Callable[[float], float], sign: float, t: float) -> float:
    return sign * f(t)


def draw() -> str:
    c = Canvas(640, 360)
    fitted = reference_fit()
    q = t_quantile(LEVEL, len(reference_residuals()) - DEGREE - 1)
    conf = partial(band_halfwidth, fitted, quantile=q, prediction=False)
    pred = partial(band_halfwidth, fitted, quantile=q, prediction=True)
    lo, hi = AX.y_range
    c.polygon([AX.px(MEASURED_TOP, lo), AX.px(250.0, lo), AX.px(250.0, hi),
               AX.px(MEASURED_TOP, hi)], fill=MUTE, opacity=SHADE_OPACITY)
    AX.frame(c, ticks((0, 50, 100, 150, 200, 250)),
             ticks((-0.2, -0.1, 0.0, 0.1, 0.2), digits=1), "temperatura (°C)", "residuo (Ω)")
    top = sample(conf, *AX.x_range, STEPS)
    fill_area(c, AX, top, [(t, -w) for t, w in top], fill=BLUE_BG)
    for sign in (1.0, -1.0):
        AX.function(c, partial(_signed, conf, sign), color=BLUE)
        AX.function(c, partial(_signed, pred, sign), color=YEL, dashed=True)
    c.line([AX.px(0.0, 0.0), AX.px(250.0, 0.0)], color=INK, width=1.0)
    dots(AX, c, reference_residuals(), color=BLUE)
    AX.note(c, 205.0, -0.225, "extrapolación", color=MUTE)
    legend(c, AX.x(5.0), AX.y(0.235),
           [("banda de confianza (la curva)", BLUE), ("banda de predicción (una medida)", YEL)],
           backdrop=True)
    return c.render()
