"""Capítulo 28: el alimentador del proyecto, con la fotovoltaica en B6 y los relés R1 y R2."""

from figures.grid_renewables import pv_extra, reference_feeder
from figures.svg import Canvas

X = 300.0


def draw() -> str:
    c = Canvas(640, 540)
    reference_feeder(
        c, X, 10,
        extras={
            3: pv_extra("FV en B3 (etapa 4)"),
            6: pv_extra("FV en B6: P y Q = \N{MINUS SIGN}0,3·P"),
        },
        notes={
            0: "tomas en 132 kV: ±10 \N{MULTIPLICATION SIGN} 1 %; R1 a la salida",
            3: "R2 a la salida hacia B4",
            6: "punto de conexión: ΔV ≤ 3 % y U ≤ 1,07",
        },
        accent=frozenset({6}),
    )
    return c.render()
