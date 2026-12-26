"""Capítulo 3: tensión de rizado en un electrolítico nuevo, al límite y seco (ESR que manda)."""

from figures.plot_axes import Plot, ticks
from figures.style import BLUE, INK, YEL
from figures.svg import Canvas

PERIOD = 10e-6
HALF = 0.5
AMPLITUDE = 0.5                   # A: rizado triangular de 1 A pico a pico
STATES = (("nuevo", 470e-6, 0.069, BLUE, 1.5), ("al límite", 352e-6, 0.138, YEL, 1.5),
          ("seco", 235e-6, 1.8, INK, 3.0))


def current(t: float) -> float:
    phase = (t % PERIOD) / PERIOD
    rising = phase < HALF
    return AMPLITUDE * (4 * phase - 1 if rising else 3 - 4 * phase)


def voltage(t: float, cap: float, esr: float, steps: int = 400) -> float:
    """ESR por la corriente más la integral de la corriente entre C (sin componente continua)."""
    dt = t / steps if t > 0 else 0.0
    charge = sum(current((k + 0.5) * dt) * dt for k in range(steps))
    mean_charge = -AMPLITUDE * PERIOD / 8      # media de la integral en un periodo
    return esr * current(t) + (charge - mean_charge) / cap


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(90, 40, 500, 260, (0, 30), (-1.2, 1.2))
    x_ticks = ticks(range(0, 31, 5), unit="\N{MICRO SIGN}s")
    y_ticks = ticks([-1, -0.5, 0, 0.5, 1], 1, "V")
    ax.frame(c, x_ticks, y_ticks, "tiempo", "tensión alterna en el condensador")
    xs = [k * 0.1 for k in range(301)]
    for _name, cap, esr, color, width in STATES:
        ax.curve(c, [(x, voltage(x * 1e-6, cap, esr)) for x in xs], color=color, width=width)
    ax.label(c, 0.6, 0.18, "nuevo: 69 mV", BLUE)
    ax.label(c, 10.6, 0.3, "al límite: 138 mV", YEL)
    ax.label(c, 0.6, 1.08, "seco: 1,8 V pico a pico", INK)
    return c.render()
