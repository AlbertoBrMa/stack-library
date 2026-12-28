"""Datos de referencia de *Sistemas eléctricos de potencia*, compartidos por las figuras.

Un solo sitio para lo que varios capítulos usan a la vez: la frecuencia, las bases del sistema
por unidad, la línea de 220 kV de referencia (con su impedancia característica y su cuadripolo) y
la topología de la red de referencia de siete nudos (líneas con sus km, grupos generadores con su
transformador elevador y cargas). Las figuras que dibujan esa red sacan de aquí los rótulos.
"""

import cmath
import math
from typing import Final, NamedTuple

F_HZ: Final = 50.0
OMEGA: Final = 2 * math.pi * F_HZ
F_WSCC_HZ: Final = 60.0                  # la red de nueve nudos del WSCC es norteamericana
OMEGA_WSCC: Final = 2 * math.pi * F_WSCC_HZ

S_BASE_MVA: Final = 100.0
U_HV_KV: Final = 220.0
U_GEN_KV: Final = 20.0

LINE_Z_KM: Final = complex(0.06, 0.40)   # Ω/km
LINE_C_KM: Final = 9.0e-9                # F/km
LINE_Y_KM: Final = 1j * OMEGA * LINE_C_KM
LINE_L_KM: Final = LINE_Z_KM.imag / OMEGA
LINE_ZC: Final = cmath.sqrt(LINE_Z_KM / LINE_Y_KM)
LINE_GAMMA: Final = cmath.sqrt(LINE_Z_KM * LINE_Y_KM)
LOSSLESS_ZC: Final = math.sqrt(LINE_L_KM / LINE_C_KM)
LOSSLESS_BETA: Final = OMEGA * math.sqrt(LINE_L_KM * LINE_C_KM)   # rad/km

TRAFO_X_PU: Final = 0.12                 # en la base propia de cada transformador elevador
TRAFO_R_PU: Final = 0.003


def z_base(u_kv: float, s_mva: float = S_BASE_MVA) -> float:
    """Impedancia base (Ω) de una zona de tensión `u_kv`."""
    return u_kv**2 / s_mva


def i_base(u_kv: float, s_mva: float = S_BASE_MVA) -> float:
    """Corriente base (A) de una zona de tensión `u_kv`."""
    return s_mva * 1e6 / (math.sqrt(3) * u_kv * 1e3)


Z_BASE_HV: Final = z_base(U_HV_KV)


def abcd(km: float) -> tuple[complex, complex]:
    """Constantes A y B del cuadripolo de `km` kilómetros de la línea de referencia."""
    gl = LINE_GAMMA * km
    return cmath.cosh(gl), LINE_ZC * cmath.sinh(gl)


def line_pu(km: float) -> tuple[complex, float]:
    """Impedancia serie y susceptancia total (p.u. a 220 kV) de `km` kilómetros de línea."""
    return LINE_Z_KM * km / Z_BASE_HV, OMEGA * LINE_C_KM * km * Z_BASE_HV


def trafo_pu(mva: float) -> complex:
    """Impedancia de cortocircuito de un transformador elevador de `mva`, en p.u. del sistema."""
    zk, rk = TRAFO_X_PU * S_BASE_MVA / mva, TRAFO_R_PU * S_BASE_MVA / mva
    return complex(rk, math.sqrt(zk**2 - rk**2))


class Line(NamedTuple):
    name: str
    start: str
    end: str
    km: float


class Unit(NamedTuple):
    """Grupo generador con su transformador elevador; sin `p_mw`, es el nudo de referencia."""

    gen: str
    bus: str
    mva: float
    v_pu: float
    p_mw: float | None = None

    @property
    def trafo(self) -> str:
        return f"T{self.gen[1:]}"


class Load(NamedTuple):
    bus: str
    p_mw: float
    q_mvar: float

    @property
    def name(self) -> str:
        return f"C{self.bus[1:]}"


REF_LINES: Final = (
    Line("L12", "N1", "N2", 60), Line("L13", "N1", "N3", 80), Line("L24", "N2", "N4", 50),
    Line("L34", "N3", "N4", 40), Line("L35", "N3", "N5", 70), Line("L45", "N4", "N5", 30),
)
REF_UNITS: Final = (Unit("G1", "N1", 500, 1.05), Unit("G3", "N3", 250, 1.04, 150))
REF_LOADS: Final = (Load("N2", 200, 80), Load("N4", 150, 50), Load("N5", 100, 40))
REF_NODES: Final = ("N1", "N2", "N3", "N4", "N5", *(u.gen for u in REF_UNITS))


def ref_line(name: str) -> Line:
    """La línea `name` de la red de referencia."""
    return next(line for line in REF_LINES if line.name == name)


def line_label(name: str) -> str:
    """Rótulo «L12 · 60 km» de una línea de la red de referencia."""
    return f"{name} · {ref_line(name).km:g} km"


__all__ = [
    "F_HZ", "F_WSCC_HZ", "LINE_C_KM", "LINE_GAMMA", "LINE_L_KM", "LINE_Y_KM",
    "LINE_ZC", "LINE_Z_KM", "LOSSLESS_BETA", "LOSSLESS_ZC", "OMEGA", "OMEGA_WSCC", "REF_LINES",
    "REF_LOADS", "REF_NODES", "REF_UNITS", "S_BASE_MVA", "TRAFO_R_PU", "TRAFO_X_PU", "U_GEN_KV",
    "U_HV_KV", "Z_BASE_HV", "Line", "Load", "Unit", "abcd", "i_base", "line_label",
    "line_pu", "ref_line", "trafo_pu", "z_base",
]
