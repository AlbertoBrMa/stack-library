"""Capítulo 5: resistencia relativa del cobre y del aluminio frente a la temperatura."""

from figures.inst_model_cables import ALPHA, MAX_TEMP, SHORT_TEMP, resistance
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, THIN, YEL
from figures.svg import Canvas

# (temperatura, nombre, posición del rótulo en unidades de los datos)
MARKS = (
    (20.0, "20 °C", (24.0, 0.95)),
    (MAX_TEMP["PVC"], "servicio PVC", (74.0, 1.13)),
    (MAX_TEMP["XLPE"], "servicio XLPE", (94.0, 1.235)),
    (SHORT_TEMP["PVC"], "cortocircuito PVC", (164.0, 1.49)),
    (SHORT_TEMP["XLPE"], "cortocircuito XLPE (250 °C)", (108.0, 1.94)),
)


def draw() -> str:
    c = Canvas(640, 400)
    ax = Plot(80, 40, 520, 280, (0.0, 260.0), (0.9, 2.0))
    ax.frame(c, ticks(range(0, 261, 40), unit="°C"), ticks([1.0, 1.2, 1.4, 1.6, 1.8, 2.0], 1),
             "temperatura del conductor", "R(θ)/R(20 °C)")
    ax.function(c, lambda t: resistance(1.0, t, "Cu"), color=BLUE)
    ax.function(c, lambda t: resistance(1.0, t, "Al"), color=YEL, dashed=True)
    for theta, name, (lx, ly) in MARKS:
        value = resistance(1.0, theta, "Cu")
        c.line([ax.px(theta, 0.9), ax.px(theta, value)], color=MUTE, width=THIN, dashed=True)
        c.circle(*ax.px(theta, value), 3, fill=BLUE)
        ax.label(c, lx, ly, f"{decimal(round(value, 2), 2)}: {name}")
    ax.label(c, 175, 1.27, f"cobre (\N{GREEK SMALL LETTER ALPHA} = {decimal(ALPHA['Cu'])})", BLUE)
    ax.label(c, 185, 1.12, f"aluminio (\N{GREEK SMALL LETTER ALPHA} = {decimal(ALPHA['Al'])})", YEL)
    return c.render()
