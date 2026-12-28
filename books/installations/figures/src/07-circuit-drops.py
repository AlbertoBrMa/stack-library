"""Capítulo 7: caída de tensión de cada circuito de la vivienda frente al límite del 3 %."""

from figures.inst_cables import Bar, limit_line, margin_bars
from figures.inst_model_cables import DROP_LIMIT, RESISTIVITY, drop_mono_pct
from figures.inst_model_house import DESIGNED_CIRCUITS, HOUSE_CIRCUITS, UPGRADES, circuit_drop
from figures.plot_axes import decimal
from figures.svg import Canvas

LEFT, TOP, WIDTH, LABEL_W = 20.0, 40.0, 480.0, 130.0
TO_LIMIT = (WIDTH - LABEL_W)          # px de la caja: el 3 %


def _pct(value: float) -> str:
    return f"{decimal(round(value, 2), 2)} %"


def draw() -> str:
    limit = DROP_LIMIT["circuito"]
    minimum = {c.name: c for c in HOUSE_CIRCUITS}
    bars = []
    for name, circuit in DESIGNED_CIRCUITS.items():
        drop = circuit_drop(name)
        if name in UPGRADES:
            basic = minimum[name]
            thin = drop_mono_pct(basic.breaker, basic.length, basic.section, RESISTIVITY["Cu"][1])
            bars.append(Bar(f"{name} con {decimal(basic.section)} mm²", thin, limit, _pct(thin)))
        bars.append(Bar(f"{name} ({decimal(circuit.section)} mm²)", drop, limit, _pct(drop)))
    c = Canvas(620, TOP + len(bars) * 30 + 10)
    margin_bars(c, LEFT, TOP, WIDTH, bars, label_width=LABEL_W)
    limit_line(c, LEFT + LABEL_W + TO_LIMIT, TOP - 4, TOP + len(bars) * 30 - 10,
               f"{decimal(limit)} %")
    return c.render()
