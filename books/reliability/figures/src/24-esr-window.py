"""Capítulo 24: la ventana de ESR del regulador y dónde cae cada condensador sustituto."""

from figures.plot_axes import decades
from figures.rel_repair import Span, range_bars
from figures.style import ACCENT, MUTED, PLAIN, WARM


def draw() -> str:
    spans = [
        Span("hoja del LM2940", 0.1, 1.0, ACCENT, "0,1 a 1 Ω"),
        Span("simulación: estable", 0.012, 2.0, MUTED, "unos 12 mΩ a 2 Ω"),
        Span("cerámico", 0.0045, 0.0055, WARM, "5 mΩ: oscila"),
        Span("polímero", 0.022, 0.026, PLAIN, "24 mΩ: estable, justo"),
        Span("electrolítico de baja Z", 0.32, 0.36, ACCENT, "0,34 Ω: bien"),
        Span("uso general, en frío", 0.5, 3.0, WARM, "hasta unos 3 Ω: oscila"),
    ]
    ticks = decades(0.001, 100, "Ω")
    return range_bars(spans, (0.001, 100), ticks, "ESR del condensador de salida",
                      x_log=True, gap=30, label_w=190)
