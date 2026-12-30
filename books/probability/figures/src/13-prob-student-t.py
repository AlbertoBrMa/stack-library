"""Capítulo 13: la t de Student frente a la normal, con el histograma del cociente simulado."""

from typing import Final

from figures.calc_labels import legend
from figures.plot_axes import Plot, decimal, ticks
from figures.prob_plot import density_histogram, normal_pdf
from figures.prob_stat_ci_model import Z95, t_pdf, t_quantile, t_statistics
from figures.style import BLUE, INK, MUTE, THIN, YEL
from figures.svg import Canvas

AX: Final = Plot(70, 30, 540, 260, (-5.0, 5.0), (0.0, 0.42))
BINS: Final = 50
DOF: Final = 4
T4_975: Final = round(t_quantile(0.975, DOF), 3)    # 2,776, como `t_cuantil` en el capítulo
Z_SHOWN: Final = round(Z95, 2)


def draw() -> str:
    c = Canvas(640, 350)
    AX.frame(c, ticks((-4, -2, 0, 2, 4)), ticks((0, 0.1, 0.2, 0.3, 0.4), digits=1),
             "t", "densidad")
    density_histogram(AX, c, t_statistics(), BINS)
    for q, color in ((Z_SHOWN, INK), (T4_975, BLUE)):
        for x in (-q, q):
            c.line([AX.px(x, 0.0), AX.px(x, 0.06)], color=color, width=THIN)
    AX.function(c, normal_pdf, color=INK)
    AX.function(c, lambda t: t_pdf(t, DOF), color=BLUE)
    AX.function(c, lambda t: t_pdf(t, 1), color=YEL)
    legend(c, 455, 60, [("normal", INK), (f"t, {DOF} g. l.", BLUE), ("t, 1 g. l. (Cauchy)", YEL)],
           backdrop=True)
    AX.note(c, 2.9, 0.075, f"±{decimal(Z_SHOWN)} y ±{decimal(T4_975)}", color=MUTE)
    return c.render()
