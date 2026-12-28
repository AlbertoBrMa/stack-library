"""El alimentador de media tensión de referencia de la parte VI (capítulos 26 a 28).

Red de 132 kV, transformador de 132/20 kV y 40 MVA con su toma, barra B0 y seis tramos aéreos de
2 km con una carga igual en cada nudo B1 a B6. `feeder_flow` lo resuelve por barrido
directo-inverso, con la fotovoltaica en B6, igual que el proyecto del capítulo 28.
"""

import math
from dataclasses import dataclass
from typing import Final

from figures.grid_model import OMEGA

BASE_MVA: Final = 10.0
BASE_KV: Final = 20.0
GRID_KV: Final = 132.0
NODES: Final = 7                         # B0 y los seis nudos con carga
TRAFO_MVA: Final = 40.0
TRAFO_UK: Final = 0.12                   # tensión de cortocircuito, en p.u. de su base
TRAFO_UR: Final = 0.004                  # parte resistiva de la de cortocircuito
IRON_LOSS_MW: Final = 0.020              # pérdidas en vacío
NO_LOAD_MVA: Final = 0.04                # potencia aparente en vacío
TAP_STEP: Final = 0.01                   # p.u. por toma
SPAN_KM: Final = 2.0
LINE_R_KM: Final = 0.35                  # Ω/km
LINE_X_KM: Final = 0.38                  # Ω/km
LINE_C_KM: Final = 10e-9                 # F/km
NODE_LOAD_MVA: Final = complex(0.4, 0.13)
SWEEPS: Final = 100
TOLERANCE: Final = 1e-10                 # p.u. de cambio de tensión para darlo por convergido

Z_BASE: Final = BASE_KV**2 / BASE_MVA
Z_TRAFO: Final = (complex(TRAFO_UR, math.sqrt(TRAFO_UK**2 - TRAFO_UR**2))
                  * BASE_KV**2 / TRAFO_MVA / Z_BASE)
Y_IRON: Final = complex(IRON_LOSS_MW, -math.sqrt(NO_LOAD_MVA**2 - IRON_LOSS_MW**2)) / BASE_MVA
Z_SPAN: Final = complex(LINE_R_KM, LINE_X_KM) * SPAN_KM / Z_BASE
Y_SPAN: Final = 1j * OMEGA * LINE_C_KM * SPAN_KM * Z_BASE


@dataclass(frozen=True)
class FeederFlow:
    """Resultado del barrido: tensiones de B0 a B6 (p.u.), corrientes de los tramos (kA), la
    potencia que entrega la red de 132 kV (MW + j Mvar) y las pérdidas activas (MW)."""

    voltages: list[float]
    currents_ka: list[float]
    source_mva: complex
    losses_mw: float


def _injections(p_pv: float, q_pv: float, scale: float) -> list[complex]:
    s = [0j] + [-NODE_LOAD_MVA * scale / BASE_MVA] * (NODES - 1)
    s[-1] += complex(p_pv, q_pv) / BASE_MVA
    return s


def feeder_flow(p_pv: float, scale: float = 1.0, tap: int = 0, q_pv: float = 0.0) -> FeederFlow:
    """Flujo de cargas con `p_pv` MW y `q_pv` Mvar en B6 y la carga multiplicada por `scale`."""
    s = _injections(p_pv, q_pv, scale)
    y = [Y_IRON + Y_SPAN / 2] + [Y_SPAN] * (NODES - 2) + [Y_SPAN / 2]
    e = 1 / (1 + TAP_STEP * tap)
    v = [complex(e)] * NODES
    branch = [0j] * NODES
    for _ in range(SWEEPS):
        total = 0j
        for k in reversed(range(NODES)):
            total += y[k] * v[k] - (s[k] / v[k]).conjugate()
            branch[k] = total
        new = [e - Z_TRAFO * branch[0]]
        for k in range(1, NODES):
            new.append(new[-1] - Z_SPAN * branch[k])
        change, v = max(abs(a - b) for a, b in zip(new, v, strict=True)), new
        if change < TOLERANCE:
            break
    amps = [abs(i) * BASE_MVA / (math.sqrt(3) * BASE_KV) for i in branch[1:]]
    return FeederFlow([abs(x) for x in v], amps, e * branch[0].conjugate() * BASE_MVA,
                      _losses(v, branch, y) * BASE_MVA)


def _losses(v: list[complex], branch: list[complex], y: list[complex]) -> float:
    series = abs(branch[0]) ** 2 * Z_TRAFO.real + sum(abs(i) ** 2 * Z_SPAN.real
                                                    for i in branch[1:])
    return series + sum(yk.real * abs(vk) ** 2 for yk, vk in zip(y, v, strict=True))


__all__ = [
    "BASE_KV", "BASE_MVA", "GRID_KV", "NODES", "NODE_LOAD_MVA", "SPAN_KM", "TRAFO_MVA", "Y_IRON",
    "Y_SPAN", "Z_SPAN", "Z_TRAFO", "FeederFlow", "feeder_flow"
]
