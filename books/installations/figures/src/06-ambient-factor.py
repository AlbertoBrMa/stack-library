"""Capítulo 6: factor de temperatura ambiente calculado y puntos de la tabla 13 de la ITC-BT-07."""

from functools import partial

from figures.inst_model_cables import MAX_TEMP, ambient_factor
from figures.plot_axes import Plot, decimal, ticks
from figures.style import BLUE, MUTE, THIN, YEL
from figures.svg import Canvas

# Tabla 13 de la ITC-BT-07 (BOE): factor para cables al aire, de 10 a 60 °C cada 5 °C.
TABLE_13 = {
    "XLPE": (1.27, 1.22, 1.18, 1.14, 1.10, 1.05, 1.00, 0.95, 0.90, 0.84, 0.77),
    "PVC": (1.41, 1.35, 1.29, 1.22, 1.15, 1.08, 1.00, 0.91, 0.81, 0.71, 0.58),
}
TEMPS = tuple(range(10, 61, 5))


def _factor(insulation: str, ambient: float) -> float:
    return ambient_factor(ambient, insulation)


def draw() -> str:
    c = Canvas(640, 360)
    ax = Plot(80, 40, 520, 260, (10.0, 60.0), (0.5, 1.5))
    ax.frame(c, ticks(range(10, 61, 10), unit="°C"), ticks([0.5, 0.75, 1.0, 1.25, 1.5], 2),
             "temperatura ambiente", "factor de corrección de Iz")
    for ins, color, dashed in (("PVC", YEL, True), ("XLPE", BLUE, False)):
        ax.function(c, partial(_factor, ins), color=color, dashed=dashed)
        for t, value in zip(TEMPS, TABLE_13[ins], strict=True):
            c.circle(*ax.px(t, value), 3.5, fill=color)
    for mark in (30.0, 40.0):
        c.line([ax.px(mark, 0.5), ax.px(mark, 1.5)], color=MUTE, width=THIN, dashed=True)
    ax.note(c, 30.5, 0.56, "referencia IEC", color=MUTE)
    ax.note(c, 40.5, 0.56, "referencia española", color=MUTE)
    pvc30 = decimal(round(ambient_factor(30, "PVC"), 2), 2)
    xlpe30 = decimal(round(ambient_factor(30, "XLPE"), 2), 2)
    ax.label(c, 13, 1.47, f"aislamiento de {decimal(MAX_TEMP['PVC'])} °C (PVC, Z1)", YEL)
    ax.label(c, 47, 1.02, f"{decimal(MAX_TEMP['XLPE'])} °C (XLPE, EPR)", BLUE)
    ax.label(c, 30.5, 1.25, f"a 30 °C: {pvc30} y {xlpe30}")
    ax.label(c, 11, 0.62, "puntos: tabla 13 de la ITC-BT-07", MUTE)
    return c.render()
