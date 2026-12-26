"""Capítulo 24: pérdidas y márgenes de tensión de tres candidatos para el MOSFET del buck."""

from figures.plot_axes import ticks
from figures.rel_repair import Span, range_bars
from figures.style import ACCENT, PLAIN, WARM

# (pérdidas de conducción + puerta en mW, V_DS del circuito / 80 % del máximo, V_GS / máximo)
DATOS = {
    "IRF9540N": (50.7 + 116.4, 19 / 80, 14 / 20),
    "IRF5305": (26.0 + 75.6, 19 / 44, 14 / 20),
    "IRLML6402": (28.2 + 14.4, 19 / 16, 14 / 12),
}
REFERENCIA = DATOS["IRF9540N"][0]


def porcentaje(valor: float) -> str:
    return f"{valor:.0%}".replace("%", " %")


def draw() -> str:
    spans = []
    for nombre, (perdidas, vds, vgs) in DATOS.items():
        spans.append(Span(f"{nombre}: pérdidas", 0, perdidas / REFERENCIA, ACCENT,
                          f"{perdidas:.0f} mW"))
        for texto, valor in (("V_DS / 80 % del máximo", vds), ("V_GS / máximo", vgs)):
            fuera = valor > 1
            nota = porcentaje(valor) + (" ¡fuera!" if fuera else "")
            spans.append(Span(texto, 0, valor, WARM if fuera else PLAIN, nota))
    marks = [(1.0, "1: el original o el límite")]
    return range_bars(spans, (0, 1.6), ticks([0, 0.4, 0.8, 1.2, 1.6]),
                      "pérdidas respecto al IRF9540N; tensiones respecto a su límite",
                      gap=26, marks=marks)
