"""Capítulo 13: cobertura exacta de Wald y de Wilson para una proporción con n = 50."""

from typing import Final

from figures.calc_labels import legend
from figures.plot_axes import Plot, ticks
from figures.prob_stat_ci_model import coverage, wald, wilson
from figures.style import BLUE, MUTE, THIN, YEL
from figures.svg import Canvas

AX: Final = Plot(70, 30, 540, 260, (0.0, 0.5), (0.0, 1.0))
N_TRIALS: Final = 50
P_STEPS: Final = 500
NOMINAL: Final = 0.95


def draw() -> str:
    c = Canvas(640, 350)
    AX.frame(c, ticks((0, 0.1, 0.2, 0.3, 0.4, 0.5), digits=1),
             ticks((0, 0.2, 0.4, 0.6, 0.8, 1.0), digits=1), "proporción verdadera p",
             "cobertura exacta")
    c.line([AX.px(0.0, NOMINAL), AX.px(0.5, NOMINAL)], color=MUTE, width=THIN, dashed=True)
    ps = [0.5 * k / P_STEPS for k in range(1, P_STEPS + 1)]
    for method, color in ((wald, YEL), (wilson, BLUE)):
        AX.curve(c, [(p, coverage(method, N_TRIALS, p)) for p in ps], color=color, width=THIN)
    legend(c, 420, 200, [("Wald", YEL), ("Wilson", BLUE)], backdrop=True)
    return c.render()
