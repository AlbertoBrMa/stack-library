"""Capítulo 3: unifilar de la red de BT de referencia, del CT a la vivienda, con su Ik1."""

from figures import grid_oneline as g
from figures import inst_symbols as s
from figures.inst_model_house import CPM_FUSE, DI_LENGTH, HOUSE_IGA
from figures.inst_model_supply import (
    CT_FUSE,
    CT_KVA,
    FEEDER_LENGTH,
    FEEDER_NEUTRAL,
    FEEDER_PHASE,
    LV_NO_LOAD_KV,
    MV_KV,
    SERVICE_LENGTH,
    SERVICE_SECTION,
    ik1,
)
from figures.plot_axes import decimal
from figures.style import BLUE, MUTE, SMALL_SIZE, THIN, Tone
from figures.svg import Canvas, TextStyle

X = 150.0
X_IK = 420.0
IK3_CT = 19.2          # kA, trifásica máxima en barras del CT (pandapower, capítulo 3)
TIMES = "\N{MULTIPLICATION SIGN}"
ONE_DECIMAL_ABOVE = 10.0   # kA: por encima, un decimal
IK = TextStyle(size=SMALL_SIZE, anchor="start", color=BLUE)
HEAD = TextStyle(size=SMALL_SIZE, anchor="start", color=MUTE, weight="600")


def ka(feeder: float, service: float) -> str:
    hi, lo = ik1(feeder, service, "max") / 1000, ik1(feeder, service, "min") / 1000
    digits = 1 if hi > ONE_DECIMAL_ABOVE else 2
    return f"{decimal(round(hi, digits), digits)} / {decimal(round(lo, digits), digits)} kA"


def mark(c: Canvas, y: float, text: str) -> None:
    c.line([(X + 70, y), (X_IK - 8, y)], color=MUTE, width=THIN, dashed=True)
    c.text(X_IK, y, text, IK)


def draw() -> str:
    c = Canvas(600, 560)
    c.text(X_IK, 24, "Ik1 máx. / mín.", HEAD)
    c.line([(X, 30), (X, 44)])
    c.text(X + 12, 34, f"red de {decimal(MV_KV)} kV", g.NOTE)
    p = g.transformer(c, X, 44, f"{CT_KVA} kVA {decimal(MV_KV)}/{decimal(LV_NO_LOAD_KV)} kV Dyn11")
    c.line([p, (X, p[1] + 36)])
    neutral = (X - 70, p[1] - 13)
    c.line([(X - 13, neutral[1]), neutral, (neutral[0], neutral[1] + 14)], width=THIN)
    g.ground(c, neutral[0], neutral[1] + 14)
    c.text(neutral[0] - 14, neutral[1], "neutro", TextStyle(size=SMALL_SIZE, anchor="end"))
    bus_y = p[1] + 36
    g.bus(c, X - 40, X + 60, bus_y)
    c.text(X - 44, bus_y, "barras BT", TextStyle(size=SMALL_SIZE, anchor="end"))
    mark(c, bus_y, f"{ka(0, 0)} (trifásica {decimal(IK3_CT)} kA)")
    p = s.fuse(c, X, bus_y, f"gG {CT_FUSE} A")
    end = (X, p[1] + 90)
    g.feeder(c, p, end, f"XZ1 Al 3{TIMES}{FEEDER_PHASE} + 1{TIMES}{FEEDER_NEUTRAL} mm², "
                        f"{decimal(FEEDER_LENGTH)} m")
    g.bus(c, X - 30, X + 30, end[1])
    c.text(X - 34, end[1], "CS", TextStyle(size=SMALL_SIZE, anchor="end"))
    mark(c, end[1], ka(FEEDER_LENGTH, 0))
    p = (X, end[1] + 60)
    g.feeder(c, end, p, f"acometida Al 2{TIMES}{SERVICE_SECTION} mm², {decimal(SERVICE_LENGTH)} m")
    cpm_top = p[1]
    mark(c, cpm_top - 8, ka(FEEDER_LENGTH, SERVICE_LENGTH))
    p = s.fuse(c, X, p[1], f"fusibles {CPM_FUSE} A")
    p = s.meter(c, X, p[1], "contador")
    c.rect(X - 34, cpm_top + 2, 170, p[1] - cpm_top - 4, dashed=True, tone=Tone("none", MUTE))
    c.text(X - 40, (cpm_top + p[1]) / 2, "CPM", TextStyle(size=SMALL_SIZE, anchor="end"))
    end = (X, p[1] + 60)
    g.feeder(c, p, end, f"derivación individual, {decimal(DI_LENGTH)} m")
    p = s.breaker(c, X, end[1], f"IGA {HOUSE_IGA} A")
    g.load(c, X, p[1], "cuadro de la vivienda")
    return c.render()
