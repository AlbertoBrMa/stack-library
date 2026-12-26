"""Capítulo 15: firmas V-I con el trazador de 10 V de pico y 1 kohm (modelos de modelos.lib)."""

from figures.plot_axes import Plot, ticks
from figures.rel_diag import (
    capacitor_signature,
    caption,
    diode,
    open_circuit,
    parallel,
    resistor,
    static_signature,
)
from figures.style import BLUE, MUTE, THIN
from figures.svg import Canvas

VP, RS = 10.0, 1e3
W, H, GAP_X, GAP_Y, LEFT, TOP = 130.0, 110.0, 30.0, 56.0, 10.0, 30.0
D1N4148 = diode(1.2e-9, 1.75)
ZENER = diode(1e-9, 1.8, bv=5.1, i_bv=5e-3, n_bv=1.5)
LED = diode(1e-19, 1.9)


def panels() -> list[tuple[str, list[tuple[float, float]]]]:
    short = [(0.0, VP / RS * k / 10) for k in range(-10, 11)]
    return [
        ("1 kΩ", static_signature(resistor(1e3), VP, RS)),
        ("1N4148", static_signature(D1N4148, VP, RS)),
        ("zener 5,1 V", static_signature(ZENER, VP, RS)),
        ("LED rojo", static_signature(LED, VP, RS)),
        ("1 \N{MICRO SIGN}F", capacitor_signature(1e-6, 100.0, VP, RS)),
        ("diodo con fuga", static_signature(parallel(D1N4148, resistor(2e3)), VP, RS)),
        ("abierto", static_signature(open_circuit(), VP, RS)),
        ("cortocircuito", short),
    ]


def draw() -> str:
    c = Canvas(2 * LEFT + 4 * W + 3 * GAP_X, TOP + 2 * (H + GAP_Y))
    for k, (name, points) in enumerate(panels()):
        col, row = k % 4, k // 4
        x0, y0 = LEFT + col * (W + GAP_X), TOP + row * (H + GAP_Y)
        p = Plot(x0, y0, W, H, (-VP, VP), (-0.011, 0.011))
        c.rect(x0, y0, W, H, radius=0, width=THIN)
        c.line([p.px(-VP, 0), p.px(VP, 0)], color=MUTE, width=THIN)
        c.line([p.px(0, -0.011), p.px(0, 0.011)], color=MUTE, width=THIN)
        p.curve(c, [(v, i) for v, i in points], color=BLUE, width=2)
        caption(c, x0, y0 - 10, name)
        for (value, text), anchor in zip(ticks([-10, 10]), ("start", "end"), strict=True):
            p.note(c, value, -0.0135, f"{text} V", color=MUTE, anchor=anchor)
    caption(c, LEFT, TOP + 2 * (H + GAP_Y) - 14, "vertical: corriente, ±10 mA")
    return c.render()
