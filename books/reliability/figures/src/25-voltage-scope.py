"""Capítulo 25: qué tensión nominal cubre cada texto de la normativa europea."""

from figures.plot_axes import decades
from figures.rel_repair import Span, range_bars
from figures.style import ACCENT, MUTED, PLAIN, WARM


def draw() -> str:
    spans = [
        Span("baja tensión, alterna", 50, 1000, ACCENT, "50 a 1000 V"),
        Span("baja tensión, continua", 75, 1500, ACCENT, "75 a 1500 V"),
        Span("CEM 2014/30/UE", 1, 10000, PLAIN),
        Span("radio 2014/53/UE", 1, 10000, WARM),
        Span("seguridad general 2023/988", 1, 10000, MUTED),
    ]
    label = "tensión nominal (sin límite: toda la barra)"
    return range_bars(spans, (1, 10000), decades(1, 10000, "V"), label,
                      x_log=True, gap=30, label_w=200,
                      marks=[(5, "5 V"), (20, "20 V"), (48, "48 V"), (230, "230 V")])
