"""Capítulo 21: corrientes de fase y de neutro de tres grupos de bombillas LED sin PFC."""

from figures.inst_model_loads import led_cycle, rms, shifted
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, INK, MUTE, YEL
from figures.svg import Canvas

PERIOD_MS = 20.0
I_SPAN = (-50.0, 50.0)
I_TICKS = ticks(range(-40, 41, 20))
T_TICKS = ticks(range(0, 21, 5), unit=" ms")
PHASES = ((0.0, BLUE, "fase a"), (1 / 3, MUTE, "fase b"), (2 / 3, YEL, "fase c"))
LEFT, WIDTH, HEIGHT = 70.0, 520.0, 160.0
TOP_PHASES, TOP_NEUTRAL = 40.0, 275.0


def draw() -> str:
    c = Canvas(660, 490)
    base = led_cycle()
    phases = Plot(LEFT, TOP_PHASES, WIDTH, HEIGHT, (0.0, PERIOD_MS), I_SPAN)
    phases.frame(c, T_TICKS, I_TICKS, "", "corriente de cada fase (A)", tick_gap=14)
    curves = [shifted(base, lag) for lag, _, _ in PHASES]
    for curve, (_, color, _) in zip(curves, PHASES, strict=True):
        phases.curve(c, curve, color=color)
    for k, (_, color, name) in enumerate(PHASES):
        phases.label(c, 0.3 + 2.6 * k, 45, name, color)
    i_phase = rms([i for _, i in curves[0]])
    neutral_curve = [(t, sum(curve[k][1] for curve in curves)) for k, (t, _) in enumerate(base)]
    i_neutral = rms([i for _, i in neutral_curve])
    neutral = Plot(LEFT, TOP_NEUTRAL, WIDTH, HEIGHT, (0.0, PERIOD_MS), I_SPAN)
    neutral.frame(c, T_TICKS, I_TICKS, "tiempo", "corriente de neutro (A)", tick_gap=14)
    neutral.curve(c, neutral_curve, color=INK)
    ratio = i_neutral / i_phase
    neutral.label(c, 0.3, 45, f"neutro: {decimal(round(ratio, 2), 2)} veces el valor eficaz "
                  "de una fase", INK)
    return c.render()
