"""Capítulo 17: escalón de 1 V a 4 V a la salida del PWM, calculado bit a bit como el firmware."""

from figures.plot_axes import Plot, ticks
from figures.sig_discrete import hold
from figures.style import BLUE, MUTE
from figures.svg import Canvas

SETTLE = 3000


def step_volts(count: int) -> list[float]:
    b, a1, a2 = (16, 31, 15), -31313, 14991
    x1 = x2 = y1 = y2 = rest = 0
    low, high = (204 - 512) << 5, (819 - 512) << 5
    out = []
    for n in range(SETTLE + count):
        x = low if n < SETTLE else high
        acc = rest + b[0] * x + b[1] * x1 + b[2] * x2 - a1 * y1 - a2 * y2
        rest = acc & 0x3FFF
        y = max(-32768, min(32767, acc >> 14))
        x2, x1, y2, y1 = x1, x, y1, y
        if n >= SETTLE - 20:
            out.append(5 * max(0, min(255, (y >> 7) + 128)) / 256)
    return out


def draw() -> str:
    c = Canvas(640, 380)
    ax = Plot(80, 40, 520, 270, (-2, 20), (0.5, 4.5))
    ax.frame(c, ticks(range(0, 21, 5), unit="ms"), ticks([1, 2, 3, 4], unit="V"),
             "tiempo desde el escalón", "salida del PWM (valor medio)")
    volts = step_volts(200)
    points = [((k - 20) / 10, v) for k, v in enumerate(volts)]
    for level in (0.996, 3.984):
        ax.curve(c, [(-2, level), (20, level)], color=MUTE, dashed=True)
    hold(ax, c, points, 0.1, color=BLUE)
    peak = max(volts)
    ax.note(c, 7.2, peak + 0.12, "pico: 4,121 V a los 6,5 ms (+137 mV)", color=BLUE)
    ax.note(c, 12, 3.75, "final: 3,984 V", color=MUTE)
    ax.note(c, -1.8, 1.15, "0,996 V", color=MUTE)
    return c.render()
